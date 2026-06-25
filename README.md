# Dyslexia Assessment & Training Platform — Backend

Voice-first, domain-personalized dyslexia assessment and training platform built with FastAPI and AWS services.

## Architecture

- **Framework**: FastAPI (Python 3.11+)
- **Database**: Aurora Serverless v2 (PostgreSQL 15)
- **Auth**: AWS Cognito (JWT)
- **Speech-to-Text**: AWS Transcribe Streaming
- **LLM**: Amazon Bedrock (Nova Lite) for sentence generation and focus parameter selection
- **Storage**: Amazon S3 (audio blobs)
- **Deployment**: EC2 (t3.medium) with Nginx + uvicorn

## Quick Start

```bash
# 1. Clone and install
python -m pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your AWS credentials and database URL

# 3. Run database migrations
alembic upgrade head

# 4. Start the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Project Structure

```
app/
├── main.py                  # FastAPI app factory
├── config.py                # Environment settings
├── api/                     # REST + WebSocket routes
├── auth/                    # Cognito JWT validation
├── transcription/           # AWS Transcribe streaming
├── scoring/                 # 5-stage scoring pipeline
├── sentence_generation/     # Nova Lite sentence gen
├── focus_selection/         # Nova Lite focus params
├── agent/                   # Strands Agent (Unit 2)
├── admin/                   # Admin CRUD (Unit 2)
├── vocabulary/              # Custom vocabulary management
└── db/                      # SQLAlchemy models + repos
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run property-based tests only
pytest -k "hypothesis"
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health check: http://localhost:8000/health
