# GlocalAd - AI-Powered Video Advertisement Generator

A Context-Aware Generative Framework for Cross-Cultural and Multi-Platform Short Video Advertisement Generation.

## Overview

GlocalAd is an AI-powered platform that automates the creation of culturally adapted, platform-optimized short video advertisements for TikTok, Instagram Reels, and YouTube Shorts. The system takes a product/brand input and generates a complete localized video ad with script, visuals, voiceover, and final video composite tailored to a target culture and platform.

## Features

- **Multi-Platform Support**: Generate ads for TikTok, Instagram Reels, and YouTube Shorts
- **Cultural Adaptation**: Tailor content for 12+ different cultures and regions
- **AI-Powered Pipeline**: 
  - LLM-based script generation (OpenAI/Groq)
  - Stable Diffusion visual generation with outpainting
  - Edge-TTS multilingual voiceover synthesis
  - Automated video compositing
- **Real-time Progress Tracking**: Monitor generation pipeline status
- **Asynchronous Processing**: Non-blocking background task processing
- **RESTful API**: Complete API for integration
- **Modern Web Dashboard**: Intuitive user interface

## Tech Stack

### Backend
- **Framework**: Django 6.0 + Django REST Framework
- **Async Tasks**: Celery + Redis
- **Database**: PostgreSQL
- **LLM**: OpenAI API or Groq (Llama 3)
- **Image Generation**: Stable Diffusion (Hugging Face Diffusers)
- **Audio Synthesis**: Edge-TTS
- **Video Processing**: FFmpeg + MoviePy

### Frontend
- **Framework**: HTML5 + CSS3 + JavaScript (Tailwind CSS)
- **UI Components**: Responsive design with Font Awesome icons
- **Real-time Updates**: Polling-based status updates

### Infrastructure
- **Containerization**: Docker + Docker Compose
- **Web Server**: Nginx (reverse proxy)
- **Message Queue**: Redis
- **Database**: PostgreSQL

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- Node.js 16+ (optional, for frontend development)
- FFmpeg (for video processing)

### 1. Clone the Repository

```bash
git clone <repository-url>
cd glocalad
```

### 2. Environment Configuration

Create a `.env` file in the project root:

```bash
cp backend/.env.example .env
```

Edit the `.env` file with your API keys:

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DATABASE_NAME=glocalad
DATABASE_USER=postgres
DATABASE_PASSWORD=postgres123
DATABASE_HOST=db
DATABASE_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0

# LLM APIs (Required)
OPENAI_API_KEY=your-openai-api-key
# OR
GROQ_API_KEY=your-groq-api-key

# Hugging Face (Optional, for custom models)
HUGGINGFACE_TOKEN=your-huggingface-token

# JWT
JWT_SECRET_KEY=your-jwt-secret-key
```

### 3. Start with Docker Compose

```bash
# Build and start all services
docker-compose up --build

# Or in detached mode
docker-compose up --build -d
```

### 4. Initialize the Database

```bash
# Run migrations
docker-compose exec backend python manage.py migrate

# Create a superuser
docker-compose exec backend python manage.py createsuperuser

# Collect static files
docker-compose exec backend python manage.py collectstatic --noinput
```

### 5. Access the Application

- **Frontend Dashboard**: http://localhost:3000
- **Backend API**: http://localhost:8000/api/
- **Admin Panel**: http://localhost:8000/admin/

## API Endpoints

### Authentication
- `POST /api/auth/login/` - Login and get JWT tokens
- `POST /api/auth/refresh/` - Refresh JWT tokens

### Advertisement Jobs
- `GET /api/` - List all jobs for authenticated user
- `POST /api/` - Create new advertisement job
- `GET /api/{id}/` - Get job details
- `GET /api/{id}/status/` - Get job status and progress
- `GET /api/{id}/download/` - Download generated video

## Usage Guide

### 1. Create an Advertisement

1. Login to the dashboard with your credentials
2. Fill in the product information:
   - Product name and description
   - Target platform (TikTok/Instagram/YouTube)
   - Target culture/region
3. Click "Generate Advertisement"
4. Monitor progress in real-time
5. Download the completed video

### 2. API Integration

```python
import requests

# Login
response = requests.post('http://localhost:8000/api/auth/login/', {
    'username': 'your_username',
    'password': 'your_password'
})
tokens = response.json()
access_token = tokens['access']

# Create job
headers = {'Authorization': f'Bearer {access_token}'}
job_data = {
    'product_name': 'Eco Water Bottle',
    'product_description': 'Sustainable water bottle made from recycled materials',
    'target_culture': 'American',
    'target_platform': 'tiktok'
}

response = requests.post('http://localhost:8000/api/', 
                        json=job_data, headers=headers)
job = response.json()

# Check status
job_id = job['id']
status_response = requests.get(f'http://localhost:8000/api/{job_id}/status/', 
                               headers=headers)
status = status_response.json()
```

## Development Setup

### Local Development

1. **Backend Setup**:
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Database setup
python manage.py migrate
python manage.py createsuperuser

# Start Django development server
python manage.py runserver
```

2. **Start Celery Worker**:
```bash
cd backend
celery -A glocalad worker --loglevel=info
```

3. **Start Celery Beat** (for periodic tasks):
```bash
cd backend
celery -A glocalad beat --loglevel=info
```

4. **Frontend Development**:
```bash
cd frontend
# Serve the HTML file with any static server
python -m http.server 3000
# Or use Live Server extension in VS Code
```

### Database Setup

#### PostgreSQL (Recommended)
```bash
# Install PostgreSQL
sudo apt-get install postgresql postgresql-contrib

# Create database
sudo -u postgres createdb glocalad

# Create user
sudo -u postgres psql
CREATE USER glocalad_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE glocalad TO glocalad_user;
\q
```

#### SQLite (Development Only)
Update `settings.py` to use SQLite:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
```

## Architecture

### Pipeline Flow

1. **Script Generation**: LLM creates culturally-aware ad script
2. **Visual Generation**: Stable Diffusion generates scene images
3. **Audio Synthesis**: Edge-TTS creates multilingual voiceover
4. **Video Compositing**: FFmpeg/MoviePy combines all assets

### Task Processing

All generation tasks run asynchronously using Celery:

```
generate_ad_chain()
  -> generate_script()
  -> generate_visuals()
  -> synthesize_audio()
  -> composite_video()
```

### File Structure

```
glocalad/
|
|-- backend/
|   |-- glocalad/          # Django project settings
|   |-- ads/               # Main app
|   |   |-- models.py      # AdJob model
|   |   |-- views.py       # API views
|   |   |-- serializers.py # DRF serializers
|   |   |-- tasks.py       # Celery tasks
|   |   |-- llm.py         # Script generation
|   |   |-- visuals.py     # Visual generation
|   |   |-- audio.py       # Audio synthesis
|   |   |-- video.py       # Video compositing
|   |-- requirements.txt
|   |-- Dockerfile
|
|-- frontend/
|   |-- index.html         # Main dashboard
|   |-- css/              # Custom styles
|   |-- js/               # JavaScript files
|
|-- docker-compose.yml
|-- nginx.conf
|-- README.md
```

## Configuration

### LLM Configuration

**OpenAI Setup**:
```env
OPENAI_API_KEY=sk-...
```

**Groq Setup** (Recommended - faster and cheaper):
```env
GROQ_API_KEY=gsk_...
```

### Platform-Specific Settings

Each platform has optimized settings in `video.py`:
- **TikTok**: 9:16 vertical, 15-30s, energetic
- **Instagram**: 9:16 vertical, 15-60s, lifestyle-focused
- **YouTube**: 9:16 vertical, 30-60s, informative

### Cultural Adaptation

Supported cultures with localized voiceovers:
- American, British, Indian, Japanese
- Chinese, Brazilian, German, Spanish
- French, Italian, Korean, Arabic

## Monitoring and Logging

### Celery Monitoring

Install Flower for Celery monitoring:
```bash
pip install flower
celery -A glocalad flower
```

Access at: http://localhost:5555

### Logging

Logs are configured in `settings.py`:
- Django logs: Console and file
- Celery task logs: Console output
- Application logs: `glocalad.log`

## Troubleshooting

### Common Issues

1. **GPU Memory Issues**:
   - Reduce Stable Diffusion image resolution
   - Use CPU mode instead of GPU
   - Limit concurrent Celery tasks

2. **Audio Synthesis Fails**:
   - Check internet connection (Edge-TTS requires internet)
   - Verify target culture voice mapping

3. **Video Generation Slow**:
   - Ensure FFmpeg is installed
   - Check available disk space
   - Monitor system resources

4. **API Rate Limits**:
   - Monitor OpenAI/Groq usage
   - Implement retry logic with exponential backoff

### Debug Mode

Enable debug mode in `.env`:
```env
DEBUG=True
LOG_LEVEL=DEBUG
```

## Production Deployment

### Environment Setup

1. **Security**:
   - Use strong SECRET_KEY
   - Set DEBUG=False
   - Configure HTTPS
   - Set up firewall rules

2. **Database**:
   - Use PostgreSQL in production
   - Set up database backups
   - Configure connection pooling

3. **Scaling**:
   - Multiple Celery workers
   - Redis cluster for high availability
   - Load balancer for Django instances

### Docker Production

```bash
# Production docker-compose.yml
docker-compose -f docker-compose.prod.yml up -d
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the API documentation

## Roadmap

- [ ] Support for additional platforms (Snapchat, Facebook Reels)
- [ ] Advanced video effects and transitions
- [ ] Custom voice cloning
- [ ] A/B testing framework
- [ ] Analytics and performance metrics
- [ ] Brand template system
- [ ] Batch processing capabilities
Updated by Manyatha for project collaboration.
