# YouTube Automation System

A Python-based system for automatically generating and uploading YouTube videos about various topics.

## Features

- **Topic Research**: Automated web search to gather interesting facts about any topic
- **Script Generation**: AI-powered script generation with engaging introductions and fact presentations
- **Image Search**: Google Custom Search integration for finding relevant images
- **Text-to-Speech**: Convert scripts to audio using gTTS (Google Text-to-Speech)
- **Video Composition**: Combine images, audio, and captions into polished videos using MoviePy
- **YouTube Upload**: Automated upload to YouTube with titles, descriptions, and hashtags
- **REST API**: FastAPI-based API for managing video jobs

## Requirements

- Python 3.10+
- Redis (for Celery task queue)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd youtube-automation
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -e .
```

4. Copy the example environment file:
```bash
cp .env.example .env
```

5. Configure your `.env` file with the required API keys:
```env
# OpenAI for script generation
OPENAI_API_KEY=your_openai_api_key

# YouTube API (Google Cloud Console)
YOUTUBE_API_KEY=your_youtube_api_key
YOUTUBE_CLIENT_ID=your_client_id
YOUTUBE_CLIENT_SECRET=your_client_secret

# Google Custom Search (for images)
GOOGLE_CSE_ID=your_cse_id
GOOGLE_API_KEY=your_google_api_key

# Redis URL (default)
REDIS_URL=redis://localhost:6379/0

# Database URL (SQLite for development)
DATABASE_URL=sqlite:///./youtube_automation.db

# TTS Provider (google, elevenlabs, azure)
TTS_PROVIDER=google

# Output directory
OUTPUT_DIR=./storage
```

## Running the Application

1. Start Redis (required for Celery):
```bash
redis-server
```

2. Start the FastAPI server:
```bash
uvicorn app.main:app --reload
```

3. In a separate terminal, start the Celery worker:
```bash
 celery -A app.tasks.celery worker --loglevel=info
```

## API Endpoints

- `POST /api/videos` - Create a new video generation job
- `GET /api/videos` - List all videos with optional filters
- `GET /api/videos/{id}` - Get video status and details
- `DELETE /api/videos/{id}` - Delete a video job
- `POST /api/videos/{id}/upload` - Manually trigger YouTube upload
- `GET /health` - Health check endpoint

## Architecture

```
youtube-automation/
├── app/
│   ├── api/          # API routes
│   ├── models/       # Database models
│   ├── services/     # Business logic services
│   ├── tasks/        # Celery tasks
│   └── utils/        # Utility functions
├── config/           # Configuration files
├── storage/          # Generated videos, audio, images
│   ├── videos/
│   ├── audio/
│   └── images/
└── pyproject.toml
```

## Development

Run tests:
```bash
pytest
```

Run linting:
```bash
ruff check .
```

Run type checking:
```bash
mypy app
```

## License

MIT