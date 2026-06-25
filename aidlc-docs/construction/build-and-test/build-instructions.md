# Build Instructions

## Prerequisites

- **Python**: 3.11+ installed
- **PostgreSQL**: Running locally (for development) or Aurora Serverless v2 endpoint available
- **AWS CLI**: Configured with credentials that have Bedrock, Transcribe, S3, and Cognito access
- **AWS Account**: With Cognito User Pool, S3 bucket, and Bedrock model access enabled

---

## Step 1: Install Dependencies

```bash
cd d:\awshackathon
python -m pip install -r requirements.txt
```

---

## Step 2: Configure Environment

```bash
cp .env.example .env
# Edit .env with actual values:
# - DATABASE_URL → your PostgreSQL/Aurora connection string
# - COGNITO_USER_POOL_ID, COGNITO_APP_CLIENT_ID, COGNITO_JWKS_URL
# - S3_AUDIO_BUCKET
# - BEDROCK_REGION (us-east-1)
```

---

## Step 3: Set Up Database

### Option A: Local PostgreSQL (development)
```bash
# Create database
createdb dyslexia

# Run migrations
alembic upgrade head
```

### Option B: Aurora Serverless v2 (production)
```bash
# Ensure DATABASE_URL in .env points to Aurora endpoint
# Run migrations
alembic upgrade head
```

---

## Step 4: Seed Domains (Optional)

After migrations, seed the 12 default domains:

```bash
python -c "
import asyncio
from app.db.engine import async_session_factory
from app.db.models import Domain

DOMAINS = ['School', 'Art', 'Music', 'Stories', 'Animals', 'Sports',
           'Movies', 'Travel', 'Food', 'Games', 'Space', 'Friends']

async def seed():
    async with async_session_factory() as db:
        for name in DOMAINS:
            db.add(Domain(name=name, is_active=True))
        await db.commit()
        print(f'Seeded {len(DOMAINS)} domains')

asyncio.run(seed())
"
```

---

## Step 5: Run the Application

### Development (with hot reload)
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Production (multiple workers)
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

---

## Step 6: Verify

- Health check: `GET http://localhost:8000/health`
- API docs: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## AWS Service Setup Checklist

| Service | Setup Required | Notes |
|---------|---------------|-------|
| Cognito | Create User Pool + App Client | Add `custom:role` attribute |
| Aurora Serverless v2 | Create cluster + instance | PostgreSQL 15, private subnet |
| S3 | Create bucket | Name matches `S3_AUDIO_BUCKET` env var |
| Bedrock | Enable Nova Lite model access | Request access in us-east-1 |
| Transcribe | No setup needed | Custom vocabs created via admin API |
| IAM | Create EC2 role | Attach Bedrock, Transcribe, S3, SecretsManager policies |
