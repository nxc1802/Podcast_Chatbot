# Better Version AI - RAG System

Hệ thống RAG (Retrieval Augmented Generation) cho kênh YouTube Better Version với Gemini AI và Pinecone.

## 🚀 Tính năng chính

- **YouTube Data Extraction**: Crawl video transcripts và metadata từ kênh YouTube
- **Semantic Search**: Tìm kiếm theo ngữ nghĩa với Gemini embeddings  
- **RAG Pipeline**: Retrieval-Augmented Generation với Gemini Flash 2.0
- **Vector Database**: Lưu trữ embeddings trong Pinecone cloud
- **Modern API**: FastAPI với Swagger documentation
- **Beautiful Frontend**: Responsive UI cho chatbot
- **Docker Support**: Container hóa hoàn chỉnh
- **Unit Tests**: Test coverage với pytest

## 📁 Project Structure

```
├── app/                    # Backend application
│   ├── api/               # FastAPI endpoints
│   ├── core/              # Configuration và settings
│   ├── models/            # Pydantic schemas
│   ├── services/          # Business logic services
│   └── tests/             # Unit tests
├── frontend/              # Frontend static files
│   ├── static/           # HTML, CSS, JS
│   └── templates/        # Jinja2 templates
├── scripts/               # Utility scripts
│   ├── build.sh          # Build script
│   ├── run.sh            # Run script
│   ├── test.sh           # Test script
│   ├── ultimate_youtube_scraper.py
│   └── pinecone_client.py
├── docker/                # Docker configuration
├── scraped_videos/        # Data storage
├── Dockerfile             # Container definition
├── docker-compose.yml     # Multi-service setup
└── requirements.txt       # Dependencies
```

## 🛠️ Cài đặt

### Option 1: Docker (Khuyến nghị)

```bash
# Clone repository
git clone <repo_url>
cd Youtube_Scrape

# Build và run
./scripts/build.sh
./scripts/run.sh

# Hoặc sử dụng docker-compose trực tiếp
docker-compose up -d
```

### Option 2: Local Development

```bash
# Tạo virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run backend
python3 -m app.main

# Run frontend (trong terminal khác)
python3 -m http.server 3000 --directory frontend/static
```

## 🔧 Configuration

### Environment Variables

Tạo file `.env` hoặc set environment variables:

```bash
# Gemini AI
GEMINI_API_KEY=your_gemini_api_key

# Pinecone
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_HOST=your_pinecone_host
PINECONE_INDEX_NAME=your_index_name

# Server
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
FRONTEND_PORT=3000
DEBUG=true
```

### Crawl YouTube Data

```bash
# Crawl kênh YouTube
cd scripts
python ultimate_youtube_scraper.py

# Upload to Pinecone
python pinecone_client.py
```

## 📖 API Documentation

Khi server đang chạy, truy cập:

- **API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Main Endpoints

- `GET /api/v1/health` - Health check
- `POST /api/v1/query` - RAG query
- `POST /api/v1/search` - Similarity search
- `GET /api/v1/stats` - Vector store statistics

### Example Query

```bash
curl -X POST "http://localhost:8000/api/v1/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Cách phát triển bản thân hiệu quả?",
    "max_results": 3,
    "include_sources": true
  }'
```

## 🧪 Testing

```bash
# Run all tests
./scripts/test.sh

# Run specific test
python -m pytest app/tests/test_services.py -v

# Run with coverage
python -m pytest --cov=app --cov-report=html

# Run in Docker
./scripts/test.sh --docker
```

## 🐳 Docker Commands

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Restart specific service
docker-compose restart backend
```

## 📊 Monitoring

### Health Checks

```bash
# Backend health
curl http://localhost:8000/api/v1/health

# Frontend health
curl http://localhost:3000/health
```

### Service Logs

```bash
# All services
docker-compose logs -f

# Backend only
docker-compose logs -f backend

# Frontend only
docker-compose logs -f frontend
```

## 🔍 Troubleshooting

### Common Issues

1. **Port conflicts**: Đổi port trong docker-compose.yml
2. **API key issues**: Kiểm tra environment variables
3. **Memory issues**: Tăng Docker memory allocation
4. **Slow responses**: Kiểm tra Pinecone connection

### Debug Mode

```bash
# Enable debug logging
export DEBUG=true
docker-compose up

# View detailed logs
docker-compose logs -f backend | grep -i error
```

## 🚀 Deployment

### Production Setup

1. **Set production environment variables**
2. **Disable debug mode**: `DEBUG=false`
3. **Use production database**: Configure Pinecone properly
4. **Set up SSL**: Use nginx with certificates
5. **Configure monitoring**: Add health checks và logging

### Scaling

```bash
# Scale backend instances
docker-compose up --scale backend=3

# Use load balancer
# Configure nginx upstream
```

## 🤝 Contributing

1. Fork repository
2. Create feature branch: `git checkout -b feature/new-feature`
3. Commit changes: `git commit -am 'Add new feature'`
4. Push branch: `git push origin feature/new-feature`
5. Create Pull Request

### Development Workflow

```bash
# Install dev dependencies
pip install -r requirements.txt

# Run tests before commit
./scripts/test.sh

# Format code
black app/
isort app/

# Lint code
flake8 app/
```

## 📝 License

MIT License - see LICENSE file for details.

## 🆘 Support

- **Issues**: Create GitHub issue
- **Questions**: Contact team
- **Documentation**: See `/docs` folder

## 🎯 Roadmap

- [ ] Authentication và authorization
- [ ] Real-time updates với WebSocket
- [ ] Advanced analytics dashboard
- [ ] Multi-language support
- [ ] Voice input/output
- [ ] Mobile app

---

**Better Version AI** - Powered by Gemini AI & Advanced RAG Technology