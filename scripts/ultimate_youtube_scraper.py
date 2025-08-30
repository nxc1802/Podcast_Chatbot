#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ultimate YouTube Scraper - Script tối ưu nhất
Crawl toàn bộ video của kênh với transcript chất lượng YouTube và segments theo timecode
"""

import json
import yt_dlp
import re
import requests
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path


# =================== CONFIGURATION ===================
# Có thể thay đổi dễ dàng
YOUTUBE_CHANNEL = "https://www.youtube.com/@betterversionvn"  # Kênh crawl
SEGMENT_DURATION_MINUTES = 3  # Số phút mỗi segment
MAX_VIDEOS = None  # None = crawl tất cả videos, số = giới hạn video
OUTPUT_DIR = "scraped_videos"  # Thư mục lưu kết quả
# =====================================================


class UltimateYouTubeScraper:
    def __init__(self):
        """Khởi tạo Ultimate YouTube Scraper"""
        self.ydl_opts = {
            'extract_flat': False,
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': ['vi', 'en'],
            'skip_download': True,
            'ignoreerrors': True,
            'quiet': True,  # Giảm noise
        }
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        # Tạo thư mục output
        Path(OUTPUT_DIR).mkdir(exist_ok=True)
    
    def get_channel_videos(self, channel_url: str) -> List[str]:
        """
        Lấy danh sách URL tất cả video của kênh
        
        Args:
            channel_url: URL kênh YouTube
            
        Returns:
            List URL của tất cả video
        """
        video_urls = []
        
        try:
            # Options để lấy playlist của kênh
            playlist_opts = {
                'extract_flat': True,
                'quiet': True,
                'ignoreerrors': True,
            }
            
            print(f"🔍 Đang tìm tất cả video từ kênh: {channel_url}")
            
            with yt_dlp.YoutubeDL(playlist_opts) as ydl:
                # Lấy thông tin kênh - thử nhiều format URL
                channel_formats = [
                    channel_url,
                    channel_url + "/videos",
                    channel_url.replace("@", "c/") + "/videos"
                ]
                
                channel_info = None
                for fmt_url in channel_formats:
                    try:
                        print(f"   🔍 Trying: {fmt_url}")
                        channel_info = ydl.extract_info(fmt_url, download=False)
                        if channel_info and 'entries' in channel_info:
                            print(f"   ✅ Success with: {fmt_url}")
                            break
                    except Exception as e:
                        print(f"   ❌ Failed: {fmt_url} - {e}")
                        continue
                
                if channel_info and 'entries' in channel_info:
                    entries = channel_info['entries']
                    
                    # Lọc các video hợp lệ - skip tabs và playlists
                    for entry in entries:
                        if (entry and 'id' in entry and 
                            entry.get('_type') in [None, 'video'] and  # Chỉ video thực
                            'Videos' not in entry.get('title', '') and  # Skip tab "Videos"
                            'Shorts' not in entry.get('title', '') and  # Skip tab "Shorts"
                            len(entry['id']) == 11):  # YouTube video ID có 11 ký tự
                            
                            video_url = f"https://www.youtube.com/watch?v={entry['id']}"
                            video_urls.append(video_url)
                            # Debug info
                            print(f"   📺 Found: {entry.get('title', 'Unknown')[:50]}... - {video_url}")
                
                # Nếu không tìm thấy video, thử truy cập trực tiếp tab Videos
                if not video_urls:
                    print("   🔄 Trying direct videos URL...")
                    try:
                        videos_url = channel_url + "/videos"
                        videos_info = ydl.extract_info(videos_url, download=False)
                        if videos_info and 'entries' in videos_info:
                            for entry in videos_info['entries']:
                                if (entry and 'id' in entry and len(entry['id']) == 11):
                                    video_url = f"https://www.youtube.com/watch?v={entry['id']}"
                                    video_urls.append(video_url)
                                    print(f"   📺 Found: {entry.get('title', 'Unknown')[:50]}...")
                    except Exception as e:
                        print(f"   ❌ Videos tab failed: {e}")
                    
                    print(f"✅ Tìm thấy {len(video_urls)} video trong kênh")
                    
                    # Giới hạn số video nếu cần
                    if MAX_VIDEOS and len(video_urls) > MAX_VIDEOS:
                        video_urls = video_urls[:MAX_VIDEOS]
                        print(f"⚡ Giới hạn {MAX_VIDEOS} video đầu tiên")
                
        except Exception as e:
            print(f"❌ Lỗi khi lấy danh sách video: {e}")
        
        return video_urls
    
    def get_high_quality_transcript(self, info: Dict) -> List[Dict[str, Any]]:
        """
        Lấy transcript chất lượng cao từ JSON3 format
        
        Args:
            info: Video info từ yt-dlp
            
        Returns:
            List transcript entries
        """
        try:
            auto_captions = info.get('automatic_captions', {})
            
            # Ưu tiên vi > en
            for lang in ['vi', 'en']:
                if lang in auto_captions:
                    caption_list = auto_captions[lang]
                    
                    # Tìm JSON3 format
                    for caption in caption_list:
                        if caption.get('ext') == 'json3':
                            transcript = self._parse_json3_transcript(caption['url'])
                            if transcript:
                                return transcript
            
        except Exception as e:
            print(f"   ⚠️  Transcript error: {e}")
        
        return []
    
    def _parse_json3_transcript(self, url: str) -> List[Dict[str, Any]]:
        """Parse JSON3 transcript format"""
        try:
            response = self.session.get(url, timeout=15)
            if response.status_code != 200:
                return []
            
            data = json.loads(response.text)
            events = data.get('events', [])
            transcript = []
            
            for event in events:
                if 'segs' not in event:
                    continue
                
                start_time = event.get('tStartMs', 0) / 1000
                duration = event.get('dDurationMs', 0) / 1000
                end_time = start_time + duration
                
                # Combine text segments
                text_parts = []
                for seg in event['segs']:
                    text = seg.get('utf8', '').strip()
                    if text:
                        text_parts.append(text)
                
                if text_parts:
                    full_text = ' '.join(text_parts).strip()
                    full_text = re.sub(r'\s+', ' ', full_text)
                    
                    if full_text and len(full_text) > 2:
                        transcript.append({
                            "start": round(start_time, 2),
                            "end": round(end_time, 2),
                            "text": full_text
                        })
            
            return transcript
            
        except Exception as e:
            print(f"   ❌ JSON3 parse error: {e}")
            return []
    
    def create_time_segments(self, transcript: List[Dict], video_duration: int) -> List[Dict[str, Any]]:
        """
        Tạo segments theo timecode
        
        Args:
            transcript: List transcript entries
            video_duration: Độ dài video (seconds)
            
        Returns:
            List segments theo timecode
        """
        if not transcript:
            return []
        
        segments = []
        segment_duration = SEGMENT_DURATION_MINUTES * 60  # Convert to seconds
        
        current_start = 0
        while current_start < video_duration:
            segment_end = min(current_start + segment_duration, video_duration)
            
            # Lấy transcript trong khoảng thời gian
            segment_entries = [
                entry for entry in transcript
                if current_start <= entry['start'] < segment_end
            ]
            
            if segment_entries:
                # Combine text
                text_content = ' '.join([entry['text'] for entry in segment_entries])
                
                # Clean text
                clean_text = re.sub(r'\s+', ' ', text_content).strip()
                
                if clean_text and len(clean_text.split()) >= 10:  # Ít nhất 10 từ
                    segment = {
                        "start": current_start,
                        "end": segment_end,
                        "duration": segment_end - current_start,
                        "text": clean_text,
                        "word_count": len(clean_text.split())
                    }
                    segments.append(segment)
            
            current_start = segment_end
        
        return segments
    
    def extract_video_data(self, video_url: str) -> Optional[Dict[str, Any]]:
        """
        Trích xuất dữ liệu từ 1 video
        
        Args:
            video_url: URL video
            
        Returns:
            Dict dữ liệu video hoặc None nếu lỗi
        """
        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = ydl.extract_info(video_url, download=False)
                
                if not info:
                    return None
                
                # Extract basic info
                video_data = {
                    "video_id": info.get('id'),
                    "url": video_url,
                    "title": info.get('title', 'Unknown'),
                    "description": info.get('description', ''),
                    "duration_seconds": info.get('duration', 0),
                    "published_date": self._format_date(info.get('upload_date')),
                    "view_count": info.get('view_count', 0),
                    "like_count": info.get('like_count', 0),
                }
                
                # Get transcript
                transcript = self.get_high_quality_transcript(info)
                if transcript:
                    video_data['transcript'] = transcript
                    video_data['transcript_count'] = len(transcript)
                    
                    # Create time-based segments
                    segments = self.create_time_segments(transcript, video_data['duration_seconds'])
                    if segments:
                        video_data['segments'] = segments
                        video_data['segment_count'] = len(segments)
                
                return video_data
                
        except Exception as e:
            print(f"   ❌ Extract error: {e}")
            return None
    
    def _format_date(self, upload_date: str) -> str:
        """Format ngày đăng"""
        if not upload_date:
            return ""
        
        try:
            dt = datetime.strptime(upload_date, '%Y%m%d')
            return dt.strftime('%Y-%m-%d')
        except:
            return upload_date
    
    def scrape_channel(self, channel_url: str):
        """
        Scrape toàn bộ kênh
        
        Args:
            channel_url: URL kênh YouTube
        """
        print("🚀 ULTIMATE YOUTUBE CHANNEL SCRAPER")
        print("=" * 60)
        print(f"🎯 Channel: {channel_url}")
        print(f"⏱️  Segment duration: {SEGMENT_DURATION_MINUTES} minutes")
        print(f"📁 Output directory: {OUTPUT_DIR}")
        if MAX_VIDEOS:
            print(f"🔢 Max videos: {MAX_VIDEOS}")
        else:
            print(f"🔢 Max videos: ALL (unlimited)")
        print()
        
        # Step 1: Get all video URLs
        video_urls = self.get_channel_videos(channel_url)
        
        if not video_urls:
            print("❌ Không tìm thấy video nào trong kênh")
            return
        
        # Step 2: Process each video
        print(f"\n📊 Đang xử lý {len(video_urls)} video...")
        print("-" * 60)
        
        successful_videos = []
        failed_videos = []
        
        for i, video_url in enumerate(video_urls, 1):
            print(f"\n🎬 Video {i}/{len(video_urls)}: {video_url}")
            
            video_data = self.extract_video_data(video_url)
            
            if video_data:
                transcript_count = video_data.get('transcript_count', 0)
                segment_count = video_data.get('segment_count', 0)
                
                print(f"   ✅ {video_data['title']}")
                print(f"   📑 {transcript_count} transcript entries")
                print(f"   🔖 {segment_count} segments ({SEGMENT_DURATION_MINUTES}min each)")
                
                successful_videos.append(video_data)
            else:
                print(f"   ❌ Failed to extract data")
                failed_videos.append(video_url)
        
        # Step 3: Save all videos to single JSON file
        if successful_videos:
            all_videos_data = {
                "channel_info": {
                    "channel_url": channel_url,
                    "crawl_timestamp": datetime.now().isoformat(),
                    "total_videos": len(successful_videos),
                    "failed_videos": len(failed_videos),
                    "success_rate": round((len(successful_videos) / (len(successful_videos) + len(failed_videos))) * 100, 1),
                    "configuration": {
                        "segment_duration_minutes": SEGMENT_DURATION_MINUTES,
                        "max_videos": MAX_VIDEOS,
                        "output_directory": OUTPUT_DIR
                    }
                },
                "videos": successful_videos,
                "failed_urls": failed_videos
            }
            
            # Save complete dataset
            complete_file = f"{OUTPUT_DIR}/complete_channel_dataset.json"
            try:
                with open(complete_file, 'w', encoding='utf-8') as f:
                    json.dump(all_videos_data, f, ensure_ascii=False, indent=2)
                print(f"\n💾 Complete dataset saved: {complete_file}")
            except Exception as e:
                print(f"\n❌ Failed to save complete dataset: {e}")
        
        # Step 4: Create summary
        self._create_channel_summary(successful_videos, failed_videos, channel_url)
    
    def _create_channel_summary(self, successful_videos: List[Dict], failed_videos: List[str], channel_url: str):
        """Tạo tóm tắt kết quả crawl kênh"""
        print(f"\n📊 TÓM TẮT KẾT QUẢ")
        print("=" * 60)
        
        total_videos = len(successful_videos) + len(failed_videos)
        success_rate = (len(successful_videos) / total_videos) * 100 if total_videos > 0 else 0
        
        print(f"🎯 Channel: {channel_url}")
        print(f"📺 Tổng video: {total_videos}")
        print(f"✅ Thành công: {len(successful_videos)} ({success_rate:.1f}%)")
        print(f"❌ Thất bại: {len(failed_videos)}")
        
        if successful_videos:
            total_transcript = sum(v.get('transcript_count', 0) for v in successful_videos)
            total_segments = sum(v.get('segment_count', 0) for v in successful_videos)
            total_duration = sum(v.get('duration_seconds', 0) for v in successful_videos)
            
            print(f"📑 Tổng transcript entries: {total_transcript:,}")
            print(f"🔖 Tổng segments: {total_segments:,}")
            print(f"⏱️  Tổng thời lượng: {total_duration//3600}h {(total_duration%3600)//60}m")
        
        # Create channel summary file
        summary = {
            "channel_url": channel_url,
            "crawl_timestamp": datetime.now().isoformat(),
            "configuration": {
                "segment_duration_minutes": SEGMENT_DURATION_MINUTES,
                "max_videos": MAX_VIDEOS,
                "output_directory": OUTPUT_DIR
            },
            "statistics": {
                "total_videos": total_videos,
                "successful_videos": len(successful_videos),
                "failed_videos": len(failed_videos),
                "success_rate": round(success_rate, 1)
            },
            "video_list": [
                {
                    "video_id": v['video_id'],
                    "title": v['title'],
                    "duration_seconds": v['duration_seconds'],
                    "transcript_count": v.get('transcript_count', 0),
                    "segment_count": v.get('segment_count', 0)
                }
                for v in successful_videos
            ],
            "failed_urls": failed_videos
        }
        
        summary_file = f"{OUTPUT_DIR}/channel_summary.json"
        try:
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            print(f"💾 Channel summary: {summary_file}")
        except Exception as e:
            print(f"❌ Summary save error: {e}")


def main():
    """Main function"""
    scraper = UltimateYouTubeScraper()
    scraper.scrape_channel(YOUTUBE_CHANNEL)


if __name__ == "__main__":
    main()
