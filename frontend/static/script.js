// Configuration
const API_BASE_URL = 'http://localhost:8000/api/v1';

// DOM Elements
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendButton = document.getElementById('sendButton');
const loadingModal = document.getElementById('loadingModal');
const suggestedQuestions = document.getElementById('suggestedQuestions');

// State
let isLoading = false;

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    checkServerHealth();
    setupEventListeners();
});

// Setup Event Listeners
function setupEventListeners() {
    messageInput.addEventListener('keypress', handleKeyPress);
    sendButton.addEventListener('click', sendMessage);
    
    // Smooth scrolling for navigation
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const targetId = this.getAttribute('href');
            const targetElement = document.querySelector(targetId);
            if (targetElement) {
                targetElement.scrollIntoView({ behavior: 'smooth' });
            }
        });
    });
    
    // Update active nav link on scroll
    window.addEventListener('scroll', updateActiveNavLink);
}

// Check Server Health
async function checkServerHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();
        
        if (data.embeddings_loaded) {
            console.log('✅ Server is healthy and ready');
            addSystemMessage(`🤖 AI đã sẵn sàng với ${data.total_embeddings} kiến thức được tải!`);
        } else {
            addSystemMessage('⚠️ AI đang tải dữ liệu, vui lòng đợi...');
        }
    } catch (error) {
        console.error('❌ Server health check failed:', error);
        addSystemMessage('❌ Không thể kết nối với AI server. Vui lòng kiểm tra kết nối.');
    }
}

// Handle Enter Key Press
function handleKeyPress(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

// Send Message
async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message || isLoading) return;
    
    // Clear input and add user message
    messageInput.value = '';
    addUserMessage(message);
    hideSuggestedQuestions();
    
    // Show loading
    setLoading(true);
    
    try {
        // Send query to backend
        const response = await fetch(`${API_BASE_URL}/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: message,
                max_results: 3,
                include_sources: true
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Add bot response
        addBotMessage(data.answer, data.sources, data.processing_time);
        
    } catch (error) {
        console.error('Error sending message:', error);
        addBotMessage(
            'Xin lỗi, đã có lỗi xảy ra khi xử lý câu hỏi của bạn. Vui lòng thử lại sau.',
            [],
            0
        );
    } finally {
        setLoading(false);
    }
}

// Ask Suggested Question
function askSuggestedQuestion(question) {
    messageInput.value = question;
    sendMessage();
}

// Add User Message to Chat
function addUserMessage(message) {
    const messageElement = document.createElement('div');
    messageElement.className = 'message user-message';
    messageElement.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-user"></i>
        </div>
        <div class="message-content">
            <p>${escapeHtml(message)}</p>
        </div>
    `;
    
    chatMessages.appendChild(messageElement);
    scrollToBottom();
}

// Add Bot Message to Chat
function addBotMessage(answer, sources = [], processingTime = 0) {
    const messageElement = document.createElement('div');
    messageElement.className = 'message bot-message';
    
    let sourcesHtml = '';
    if (sources && sources.length > 0) {
        sourcesHtml = `
            <div class="sources">
                <h4><i class="fas fa-book"></i> Nguồn tham khảo:</h4>
                ${sources.map((source, index) => `
                    <div class="source-item">
                        <a href="${source.video_url}" target="_blank">
                            <i class="fab fa-youtube"></i>
                            ${escapeHtml(source.video_title)}
                        </a>
                        <div class="source-score">
                            Độ liên quan: ${(source.similarity_score * 100).toFixed(1)}%
                        </div>
                        <div class="source-preview">
                            ${escapeHtml(source.text_preview)}
                        </div>
                    </div>
                `).join('')}
                <div class="processing-time">
                    <i class="fas fa-clock"></i>
                    Thời gian xử lý: ${processingTime.toFixed(2)}s
                </div>
            </div>
        `;
    }
    
    messageElement.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-robot"></i>
        </div>
        <div class="message-content">
            <p>${formatBotResponse(answer)}</p>
            ${sourcesHtml}
        </div>
    `;
    
    chatMessages.appendChild(messageElement);
    scrollToBottom();
}

// Add System Message
function addSystemMessage(message) {
    const messageElement = document.createElement('div');
    messageElement.className = 'message bot-message';
    messageElement.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-info-circle"></i>
        </div>
        <div class="message-content">
            <p>${message}</p>
        </div>
    `;
    
    chatMessages.appendChild(messageElement);
    scrollToBottom();
}

// Format Bot Response (preserve line breaks and formatting)
function formatBotResponse(text) {
    return text
        .replace(/\n\n/g, '</p><p>')
        .replace(/\n/g, '<br>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>');
}

// Escape HTML
function escapeHtml(unsafe) {
    return unsafe
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// Set Loading State
function setLoading(loading) {
    isLoading = loading;
    sendButton.disabled = loading;
    messageInput.disabled = loading;
    
    if (loading) {
        loadingModal.style.display = 'block';
        sendButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    } else {
        loadingModal.style.display = 'none';
        sendButton.innerHTML = '<i class="fas fa-paper-plane"></i>';
    }
}

// Hide Suggested Questions
function hideSuggestedQuestions() {
    if (chatMessages.children.length > 1) { // More than just the welcome message
        suggestedQuestions.style.display = 'none';
    }
}

// Scroll to Bottom of Chat
function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Smooth Scroll Functions
function scrollToChat() {
    document.getElementById('chat').scrollIntoView({ behavior: 'smooth' });
}

function scrollToAbout() {
    document.getElementById('about').scrollIntoView({ behavior: 'smooth' });
}

// Update Active Navigation Link
function updateActiveNavLink() {
    const sections = ['home', 'about', 'chat'];
    const scrollPosition = window.scrollY + 100;
    
    sections.forEach(sectionId => {
        const section = document.getElementById(sectionId);
        const navLink = document.querySelector(`a[href="#${sectionId}"]`);
        
        if (section && navLink) {
            const sectionTop = section.offsetTop;
            const sectionBottom = sectionTop + section.offsetHeight;
            
            if (scrollPosition >= sectionTop && scrollPosition < sectionBottom) {
                // Remove active class from all nav links
                document.querySelectorAll('.nav-link').forEach(link => {
                    link.classList.remove('active');
                });
                // Add active class to current nav link
                navLink.classList.add('active');
            }
        }
    });
}

// Easter Egg - Konami Code
let konamiCode = [];
const konamiSequence = [
    'ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown',
    'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight',
    'KeyB', 'KeyA'
];

document.addEventListener('keydown', function(e) {
    konamiCode.push(e.code);
    if (konamiCode.length > konamiSequence.length) {
        konamiCode.shift();
    }
    
    if (konamiCode.join('') === konamiSequence.join('')) {
        addSystemMessage('🎉 Konami Code activated! You found the easter egg! 🎊');
        konamiCode = [];
    }
});

// Theme Toggle (Future enhancement)
function toggleTheme() {
    document.body.classList.toggle('dark-theme');
    const isDark = document.body.classList.contains('dark-theme');
    localStorage.setItem('theme', isDark ? 'dark' : 'light');
}

// Load saved theme
function loadTheme() {
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
        document.body.classList.add('dark-theme');
    }
}

// Initialize theme
loadTheme();

// Typing indicator (Future enhancement)
function showTypingIndicator() {
    const typingElement = document.createElement('div');
    typingElement.className = 'message bot-message typing-indicator';
    typingElement.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-robot"></i>
        </div>
        <div class="message-content">
            <div class="typing-dots">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;
    
    chatMessages.appendChild(typingElement);
    scrollToBottom();
    
    return typingElement;
}

function hideTypingIndicator(element) {
    if (element && element.parentNode) {
        element.parentNode.removeChild(element);
    }
}

// Performance monitoring
function measurePerformance(name, fn) {
    const start = performance.now();
    const result = fn();
    const end = performance.now();
    console.log(`${name} took ${end - start} milliseconds.`);
    return result;
}

// Error boundary
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
    addSystemMessage('❌ Đã xảy ra lỗi không mong muốn. Vui lòng refresh trang.');
});

// Service Worker registration (for PWA - future enhancement)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        navigator.serviceWorker.register('/sw.js')
            .then(function(registration) {
                console.log('SW registered: ', registration);
            })
            .catch(function(registrationError) {
                console.log('SW registration failed: ', registrationError);
            });
    });
}

// Analytics (future enhancement)
function trackEvent(category, action, label) {
    if (typeof gtag !== 'undefined') {
        gtag('event', action, {
            event_category: category,
            event_label: label
        });
    }
}

// Export functions for external use
window.BetterVersionAI = {
    sendMessage,
    askSuggestedQuestion,
    scrollToChat,
    scrollToAbout,
    toggleTheme
};
