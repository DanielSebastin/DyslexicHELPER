# Deployment Architecture — Unit 1: Core Platform

---

## Architecture Diagram

```
                    Internet
                       |
                       v
              +----------------+
              |   Elastic IP   |
              |  (or Route 53) |
              +-------+--------+
                      |
                      v
         +------------------------+
         |     EC2 (t3.medium)    |
         |   Public Subnet AZ-a   |
         |                        |
         |  +------------------+  |
         |  |      Nginx       |  |
         |  | (SSL + WS proxy) |  |
         |  +--------+---------+  |
         |           |            |
         |  +--------v---------+  |
         |  |    uvicorn       |  |
         |  |  FastAPI App     |  |
         |  |  (4 workers)     |  |
         |  +--+----+----+----+  |
         |     |    |    |    |   |
         +-----|----|----|----+---+
               |    |    |    |
     +---------+    |    |    +----------+
     |              |    |               |
     v              v    v               v
+--------+   +----------+--------+  +--------+
| Aurora  |   | Transcribe | Bedrock| |   S3   |
| Srvless |   | Streaming  | Nova  | | Audio  |
| v2 (PG) |   |            | Lite  | | Bucket |
+--------+   +----------+--------+  +--------+
Private Subnet            us-east-1 + ap-south-1

+------------------+
| CloudWatch       |
| (Logs + Metrics) |
+------------------+

+------------------+
| Cognito          |
| (User Pool)      |
| (JWT validation) |
+------------------+
```

---

## Deployment Process (EC2)

### Initial Setup
```bash
# 1. Launch EC2 instance (Amazon Linux 2023, t3.medium)
# 2. Attach IAM role (dyslexia-platform-ec2-role)
# 3. Allocate Elastic IP and associate

# 4. Install dependencies
sudo yum update -y
sudo yum install -y python3.11 python3.11-pip nginx git

# 5. Clone/deploy application code
cd /opt
git clone <repo-url> dyslexia-platform
cd dyslexia-platform
python3.11 -m pip install -r requirements.txt

# 6. Configure environment
cp .env.example .env
# Edit .env with actual values (DB URL from Secrets Manager, Cognito IDs, etc.)

# 7. Run database migrations
alembic upgrade head

# 8. Configure Nginx
sudo cp deploy/nginx.conf /etc/nginx/conf.d/dyslexia.conf
sudo systemctl restart nginx

# 9. Set up systemd service
sudo cp deploy/dyslexia.service /etc/systemd/system/
sudo systemctl enable dyslexia
sudo systemctl start dyslexia
```

### Application Service (systemd)
```ini
[Unit]
Description=Dyslexia Platform FastAPI
After=network.target

[Service]
Type=exec
User=ec2-user
WorkingDirectory=/opt/dyslexia-platform
EnvironmentFile=/opt/dyslexia-platform/.env
ExecStart=/usr/bin/python3.11 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### Nginx Configuration
```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 300s;
    }
}

server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$host$request_uri;
}
```

---

## Aurora Serverless v2 Setup

```bash
# Create via AWS CLI (or Console)
aws rds create-db-cluster \
  --db-cluster-identifier dyslexia-db \
  --engine aurora-postgresql \
  --engine-version 15.4 \
  --serverless-v2-scaling-configuration MinCapacity=0.5,MaxCapacity=4 \
  --master-username dbadmin \
  --manage-master-user-password \
  --vpc-security-group-ids sg-xxxxx \
  --db-subnet-group-name dyslexia-private-subnets \
  --region us-east-1

aws rds create-db-instance \
  --db-instance-identifier dyslexia-db-instance-1 \
  --db-cluster-identifier dyslexia-db \
  --db-instance-class db.serverless \
  --engine aurora-postgresql \
  --region us-east-1
```

---

## Cognito Setup

```bash
# Create user pool
aws cognito-idp create-user-pool \
  --pool-name dyslexia-platform-users \
  --policies '{"PasswordPolicy":{"MinimumLength":8,"RequireUppercase":true,"RequireNumbers":true}}' \
  --schema '[{"Name":"role","AttributeDataType":"String","Mutable":true}]' \
  --region us-east-1

# Create app client (no secret — public client)
aws cognito-idp create-user-pool-client \
  --user-pool-id us-east-1_XXXXXXX \
  --client-name dyslexia-platform-api \
  --explicit-auth-flows USER_PASSWORD_AUTH REFRESH_TOKEN_AUTH \
  --region us-east-1
```

---

## S3 Bucket Setup

```bash
aws s3 mb s3://dyslexia-platform-audio-$(aws sts get-caller-identity --query Account --output text) \
  --region us-east-1

# Optional lifecycle rule (expire audio after 90 days)
aws s3api put-bucket-lifecycle-configuration \
  --bucket dyslexia-platform-audio-XXXX \
  --lifecycle-configuration '{
    "Rules": [{"ID": "expire-audio", "Status": "Enabled",
    "Expiration": {"Days": 90}, "Filter": {"Prefix": "audio/"}}]
  }'
```

---

## Cross-Region Strategy

All services run in **us-east-1**. No cross-region calls.

| Service | Region |
|---------|--------|
| EC2, Aurora, S3, Transcribe, Cognito | us-east-1 |
| Bedrock (sentence gen) | us-east-1 |
| Bedrock (focus selection) | us-east-1 |

---

## Scaling Notes (10-50 concurrent users)

- **EC2 t3.medium** (4 uvicorn workers): handles 50 concurrent REST + WebSocket connections comfortably
- **Aurora Serverless v2** (0.5-4 ACU): auto-scales with query load, no manual intervention
- **Transcribe Streaming**: Each active WebSocket = 1 Transcribe stream. AWS default limit: 25 concurrent streams (request increase to 100 if needed)
- **Bedrock**: Default throughput sufficient for 50 concurrent users (requests are brief text completions)

**Bottleneck to watch**: Transcribe concurrent stream limit. Monitor and request increase via AWS Support if approaching 25.
