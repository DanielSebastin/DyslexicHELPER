# Infrastructure Design — Unit 1: Core Platform

---

## Service Mapping

| Logical Component | AWS Service | Configuration |
|-------------------|-------------|---------------|
| Compute (FastAPI) | EC2 (t3.medium or t3.large) | Amazon Linux 2023, Python 3.11+, uvicorn |
| Database | Aurora Serverless v2 (PostgreSQL 15) | us-east-1, min 0.5 ACU / max 4 ACU |
| Authentication | AWS Cognito | User pool + app client, JWT RS256 |
| Speech-to-Text | AWS Transcribe Streaming | Per-session streaming connection |
| Vocabulary Mgmt | AWS Transcribe Custom Vocabulary API | Per domain×language vocabulary |
| Sentence Gen LLM | Amazon Bedrock (Nova Lite) | us-east-1, model: amazon.nova-lite-v1:0 |
| Focus Param LLM | Amazon Bedrock (Nova Lite) | us-east-1, model: amazon.nova-lite-v1:0 |
| Audio Storage | Amazon S3 | Bucket in us-east-1, pre-signed URL upload |
| Monitoring | Amazon CloudWatch | Logs + custom metrics |

---

## Compute — EC2 Configuration

```yaml
Instance Type: t3.medium (2 vCPU, 4 GB RAM) — upgrade to t3.large if needed
AMI: Amazon Linux 2023
Region: us-east-1
Security Group:
  Inbound:
    - Port 443 (HTTPS) from 0.0.0.0/0
    - Port 80 (HTTP, redirect to HTTPS) from 0.0.0.0/0
    - Port 22 (SSH) from your IP only
  Outbound:
    - All traffic allowed (AWS service access)

Application Server:
  Runtime: Python 3.11+
  ASGI Server: uvicorn with --workers 4 (or gunicorn + uvicorn workers)
  Process Manager: systemd service
  Port: 8000 (behind reverse proxy)

Reverse Proxy: Nginx
  - SSL termination (Let's Encrypt or ACM certificate)
  - Proxy pass to localhost:8000
  - WebSocket upgrade support for /ws/* routes
```

---

## Database — Aurora Serverless v2

```yaml
Engine: PostgreSQL 15
Cluster Mode: Serverless v2
Region: us-east-1
Min ACU: 0.5
Max ACU: 4 (auto-scales based on load)
Storage: Auto-scaling (no pre-provisioning)

Connection:
  Library: asyncpg (async PostgreSQL driver)
  Pool: SQLAlchemy async session with pool_size=10, max_overflow=20
  URL format: postgresql+asyncpg://{user}:{password}@{host}:5432/{dbname}

Security:
  VPC: Same VPC as EC2
  Security Group: Allow port 5432 from EC2 security group only
  Credentials: AWS Secrets Manager (rotated)
  SSL: Required (rds-ca-bundle)

Migrations: Alembic (async-compatible)
```

---

## Authentication — AWS Cognito

```yaml
User Pool:
  Region: us-east-1
  Name: dyslexia-platform-users
  Sign-in: Email
  MFA: Optional (not enforced for hackathon)
  Password policy: Minimum 8 chars, 1 uppercase, 1 number

App Client:
  Name: dyslexia-platform-api
  Auth flows: USER_PASSWORD_AUTH, REFRESH_TOKEN_AUTH
  Token validity: Access=1hr, Refresh=30days
  Generate client secret: No (public client for SPA/mobile)

Custom Attributes:
  custom:role — "user" | "admin" (used for admin guard)

JWT Validation (server-side):
  JWKS URL: https://cognito-idp.us-east-1.amazonaws.com/{pool_id}/.well-known/jwks.json
  Algorithm: RS256
  Required claims: sub, exp, aud, iss
  Cache JWKS: Yes (refresh every 24h or on key-miss)
```

---

## Speech-to-Text — AWS Transcribe Streaming

```yaml
API: StartStreamTranscription (HTTP/2 streaming)
Region: us-east-1 (same as compute)
SDK: boto3 / amazon-transcribe-streaming-sdk

Per-Session Config:
  LanguageCode: {session.language}  # e.g., "en-US", "hi-IN"
  MediaEncoding: pcm  # 16-bit PCM, 16kHz sample rate
  MediaSampleRateHertz: 16000
  VocabularyName: {domain}_{language}_vocab  # only if status=READY
  EnablePartialResultsStabilization: true
  PartialResultsStability: high

Audio Format from Client:
  Expected: PCM 16-bit, 16kHz mono
  Alternative: WebM/Opus (client encodes, server decodes if needed)
  Chunk size: ~100ms of audio per WebSocket message (~3.2KB at 16kHz/16bit)

Connection Lifecycle:
  1. Client opens WebSocket → server opens Transcribe stream
  2. Audio chunks forwarded until client signals end
  3. Server reads transcript events, forwards word-level data to client
  4. On close: aggregate final transcript, persist
```

---

## LLM — Amazon Bedrock (Nova Lite)

```yaml
Sentence Generation:
  Region: us-east-1
  Model ID: amazon.nova-lite-v1:0
  API: InvokeModel (Bedrock Runtime)
  Temperature: 0.7
  Max tokens: 500
  Input: Prompt with user block + rules
  Output: Text (parsed for [EASY]/[DOMAIN]/[HARD] labels)

Focus Parameter Selection:
  Region: us-east-1
  Model ID: amazon.nova-lite-v1:0
  API: InvokeModel (Bedrock Runtime)
  Temperature: 0.3 (more deterministic for selection logic)
  Max tokens: 200
  Input: 15 scores + level_id + lesson_no + selection logic prompt
  Output: JSON {"focus_parameters": [...]}

SDK: boto3 bedrock-runtime client
  - Sentence gen: client configured for us-east-1
  - Focus selection: same client, us-east-1

Error Handling:
  - Timeout: 30 seconds
  - Retry: 1 retry with exponential backoff
  - Fallback: Return error to caller (no silent defaults)
```

---

## Audio Storage — Amazon S3

```yaml
Bucket:
  Name: dyslexia-platform-audio-{account-id}
  Region: us-east-1
  Versioning: Disabled (not needed)
  Lifecycle: Optional — expire after 90 days (configurable)

Pre-Signed URL:
  Operation: PutObject
  Expiry: 900 seconds (15 minutes)
  Key pattern: audio/{user_id}/{session_id}/{difficulty}.webm
  Content-Type: audio/webm or audio/pcm

Access:
  EC2 IAM role: s3:PutObject, s3:GetObject on bucket
  Client: Uses pre-signed URL (no direct AWS credentials)
```

---

## Monitoring — Amazon CloudWatch

```yaml
Log Groups:
  /dyslexia-platform/app — Application logs (structured JSON)
  /dyslexia-platform/access — Nginx access logs

Custom Metrics (via boto3 put_metric_data or embedded metric format):
  - SessionsCompleted (count)
  - ScoringDuration (milliseconds)
  - TranscribeStreamErrors (count)
  - LLMLatency (milliseconds, per-call)
  - FlaggedSessions (count by flag type)
  - ActiveWebSocketConnections (gauge)

Alarms:
  - TranscribeStreamErrors > 5 in 5 minutes → SNS notification
  - LLMLatency > 10000ms → SNS notification
  - 5xx error rate > 5% → SNS notification

Logging Library: Python structlog (JSON output) → CloudWatch agent
```

---

## Networking

```yaml
VPC:
  CIDR: 10.0.0.0/16
  Public Subnets: 2 (for EC2 — internet-facing)
  Private Subnets: 2 (for Aurora — no internet access)
  NAT Gateway: 1 (for private subnet outbound — Aurora doesn't need it, but useful if Lambda added later)

EC2:
  Subnet: Public
  Elastic IP: Yes (stable DNS)
  Or: Application Load Balancer (optional, overkill for single instance)

Aurora:
  Subnet: Private (DB subnet group across 2 AZs)
  No public access

DNS:
  Option A: Elastic IP + custom domain (Route 53 A record)
  Option B: Direct IP for hackathon
```

---

## IAM — EC2 Instance Role

```yaml
Role: dyslexia-platform-ec2-role

Policies:
  - AmazonTranscribeFullAccess (streaming + vocabulary management)
  - AmazonBedrockFullAccess (InvokeModel for Nova Lite in both regions)
  - AmazonS3 custom policy:
      s3:PutObject, s3:GetObject on dyslexia-platform-audio-* bucket
  - SecretsManager read:
      secretsmanager:GetSecretValue on db-credentials secret
  - CloudWatch:
      logs:CreateLogGroup, logs:CreateLogStream, logs:PutLogEvents
      cloudwatch:PutMetricData
  - Cognito (read-only for JWKS — actually fetched via HTTPS, no IAM needed)
```

---

## Environment Variables (app.config)

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@aurora-endpoint:5432/dyslexia

# AWS
AWS_REGION=us-east-1
S3_AUDIO_BUCKET=dyslexia-platform-audio-{account-id}

# Cognito
COGNITO_USER_POOL_ID=us-east-1_XXXXXXXXX
COGNITO_APP_CLIENT_ID=xxxxxxxxxxxxxxxxxxxxxxxxxx
COGNITO_JWKS_URL=https://cognito-idp.us-east-1.amazonaws.com/{pool_id}/.well-known/jwks.json

# Bedrock
BEDROCK_MODEL_ID=amazon.nova-lite-v1:0
BEDROCK_REGION=us-east-1

# App
APP_ENV=production
LOG_LEVEL=INFO
UVICORN_WORKERS=4
```
