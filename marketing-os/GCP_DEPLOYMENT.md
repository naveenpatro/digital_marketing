# GCP Deployment Guide - Marketing OS

Complete guide to deploying Marketing OS on Google Cloud Platform with Vertex AI.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Google Cloud                          │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │              Cloud Run (Web)                      │   │
│  │  • Flask Application                             │   │
│  │  • Auto-scaling instances                        │   │
│  │  • HTTPS endpoints                               │   │
│  └──────────────────────────────────────────────────┘   │
│                         │                                │
│  ┌──────────────────────────────────────────────────┐   │
│  │           Cloud Run (Worker)                      │   │
│  │  • Background task processor                     │   │
│  │  • Pulls from Redis queue                        │   │
│  └──────────────────────────────────────────────────┘   │
│                         │                                │
│  ┌──────────────────────┴──────────────────────────┐   │
│  │                                                   │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌──────────┐ │   │
│  │  │  Cloud SQL  │  │ Memorystore │  │ Vertex AI│ │   │
│  │  │ (PostgreSQL)│  │   (Redis)   │  │ (Gemini) │ │   │
│  │  └─────────────┘  └─────────────┘  └──────────┘ │   │
│  │                                                   │   │
│  └───────────────────────────────────────────────────┘  │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │           IAM & Security                          │   │
│  │  • Service Accounts                              │   │
│  │  • VPC Networks                                  │   │
│  │  • Secrets Manager                               │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

## Prerequisites

1. **GCP Account**
   - Active GCP project
   - Billing enabled
   - Owner or Editor role

2. **Local Tools**
   ```bash
   # Install Google Cloud SDK
   # macOS:
   brew install --cask google-cloud-sdk
   
   # Linux:
   curl https://sdk.cloud.google.com | bash
   
   # Windows:
   # Download from: https://cloud.google.com/sdk/docs/install
   ```

3. **Enable Required APIs**
   ```bash
   gcloud services enable \
     run.googleapis.com \
     sqladmin.googleapis.com \
     redis.googleapis.com \
     aiplatform.googleapis.com \
     secretmanager.googleapis.com \
     cloudbuild.googleapis.com
   ```

## Step 1: Initial GCP Setup

### 1.1 Create Project (if needed)
```bash
# Set your project ID
export PROJECT_ID="marketing-os-prod"
export REGION="us-central1"

# Create project
gcloud projects create $PROJECT_ID --name="Marketing OS"

# Set as active project
gcloud config set project $PROJECT_ID

# Link billing account (required)
# List billing accounts:
gcloud billing accounts list
# Link to project:
gcloud billing projects link $PROJECT_ID --billing-account=BILLING_ACCOUNT_ID
```

### 1.2 Set Default Region
```bash
gcloud config set run/region $REGION
gcloud config set compute/region $REGION
```

## Step 2: Create Service Account

```bash
# Create service account for the application
gcloud iam service-accounts create marketing-os-sa \
  --display-name="Marketing OS Service Account"

# Grant necessary roles
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:marketing-os-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:marketing-os-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/cloudsql.client"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:marketing-os-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/redis.editor"

# Create and download key
gcloud iam service-accounts keys create ~/marketing-os-key.json \
  --iam-account=marketing-os-sa@$PROJECT_ID.iam.gserviceaccount.com

echo "Service account key saved to: ~/marketing-os-key.json"
```

## Step 3: Set Up Cloud SQL (PostgreSQL)

```bash
# Create Cloud SQL instance
gcloud sql instances create marketing-os-db \
  --database-version=POSTGRES_15 \
  --tier=db-f1-micro \
  --region=$REGION \
  --storage-type=SSD \
  --storage-size=10GB \
  --backup-start-time=03:00

# Set root password
gcloud sql users set-password postgres \
  --instance=marketing-os-db \
  --password=CHOOSE_STRONG_PASSWORD

# Create application database
gcloud sql databases create marketing_os \
  --instance=marketing-os-db

# Create application user
gcloud sql users create marketing_user \
  --instance=marketing-os-db \
  --password=CHOOSE_USER_PASSWORD

# Get connection name (needed later)
gcloud sql instances describe marketing-os-db \
  --format='value(connectionName)'
# Save this value: PROJECT_ID:REGION:marketing-os-db
```

## Step 4: Set Up Memorystore (Redis)

```bash
# Create Redis instance (1GB basic tier)
gcloud redis instances create marketing-os-redis \
  --size=1 \
  --region=$REGION \
  --tier=basic \
  --redis-version=redis_6_x

# Wait for creation (takes ~5 minutes)
gcloud redis instances describe marketing-os-redis \
  --region=$REGION \
  --format='value(state)'

# Get Redis host and port (needed later)
gcloud redis instances describe marketing-os-redis \
  --region=$REGION \
  --format='value(host,port)'
# Example output: 10.0.0.3 6379
```

## Step 5: Configure Secrets Manager

```bash
# Store database password
echo -n "YOUR_DB_PASSWORD" | \
  gcloud secrets create db-password --data-file=-

# Store Redis URL
REDIS_HOST=$(gcloud redis instances describe marketing-os-redis \
  --region=$REGION --format='value(host)')
REDIS_PORT=$(gcloud redis instances describe marketing-os-redis \
  --region=$REGION --format='value(port)')

echo -n "redis://$REDIS_HOST:$REDIS_PORT/0" | \
  gcloud secrets create redis-url --data-file=-

# Store secret key for Flask
python -c "import secrets; print(secrets.token_hex(32))" | \
  gcloud secrets create flask-secret-key --data-file=-

# Grant service account access to secrets
for SECRET in db-password redis-url flask-secret-key; do
  gcloud secrets add-iam-policy-binding $SECRET \
    --member="serviceAccount:marketing-os-sa@$PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
done
```

## Step 6: Configure Vertex AI

Vertex AI is automatically available in your project. No setup needed!

Just ensure the API is enabled (done in prerequisites):
```bash
# Verify Vertex AI is enabled
gcloud services list --enabled | grep aiplatform

# Test Vertex AI access
gcloud ai models list --region=$REGION
```

**Available Models:**
- `gemini-pro` - Best for text generation (recommended)
- `gemini-pro-vision` - For multimodal (text + images)
- `text-bison` - PaLM 2 for text

## Step 7: Build and Deploy Application

### 7.1 Create Dockerfile

Create `Dockerfile` in project root:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080

# Run application
CMD exec gunicorn --bind :8080 --workers 4 --timeout 300 "app:create_app()"
```

### 7.2 Create Dockerfile.worker

Create `Dockerfile.worker`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Run worker
CMD ["python", "worker.py"]
```

### 7.3 Update requirements.txt

Add gunicorn and Cloud SQL proxy:
```bash
echo "gunicorn==21.2.0" >> requirements.txt
echo "cloud-sql-python-connector[pg8000]==1.4.3" >> requirements.txt
```

### 7.4 Build and Push Images

```bash
# Build web application image
gcloud builds submit --tag gcr.io/$PROJECT_ID/marketing-os-web

# Build worker image
gcloud builds submit --tag gcr.io/$PROJECT_ID/marketing-os-worker \
  --file Dockerfile.worker
```

### 7.5 Deploy to Cloud Run

**Deploy Web Application:**
```bash
# Get Cloud SQL connection name
SQL_CONNECTION=$(gcloud sql instances describe marketing-os-db \
  --format='value(connectionName)')

# Deploy
gcloud run deploy marketing-os-web \
  --image gcr.io/$PROJECT_ID/marketing-os-web \
  --platform managed \
  --region $REGION \
  --service-account marketing-os-sa@$PROJECT_ID.iam.gserviceaccount.com \
  --add-cloudsql-instances $SQL_CONNECTION \
  --set-env-vars "GCP_PROJECT_ID=$PROJECT_ID,GCP_LOCATION=$REGION,VERTEX_AI_MODEL=gemini-pro" \
  --set-secrets "SECRET_KEY=flask-secret-key:latest,DATABASE_URL=db-password:latest,REDIS_URL=redis-url:latest" \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 2 \
  --timeout 300 \
  --max-instances 10 \
  --min-instances 1
```

**Deploy Worker:**
```bash
gcloud run deploy marketing-os-worker \
  --image gcr.io/$PROJECT_ID/marketing-os-worker \
  --platform managed \
  --region $REGION \
  --service-account marketing-os-sa@$PROJECT_ID.iam.gserviceaccount.com \
  --add-cloudsql-instances $SQL_CONNECTION \
  --set-env-vars "GCP_PROJECT_ID=$PROJECT_ID,GCP_LOCATION=$REGION,VERTEX_AI_MODEL=gemini-pro" \
  --set-secrets "SECRET_KEY=flask-secret-key:latest,DATABASE_URL=db-password:latest,REDIS_URL=redis-url:latest" \
  --no-allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --timeout 3600 \
  --max-instances 5 \
  --min-instances 1
```

## Step 8: Initialize Database

```bash
# Get web service URL
WEB_URL=$(gcloud run services describe marketing-os-web \
  --region $REGION --format='value(status.url)')

# Connect to Cloud SQL to run migrations
gcloud sql connect marketing-os-db --user=marketing_user

# Inside psql:
# \c marketing_os
# Then run seed_data.py via Cloud Run job or locally with Cloud SQL proxy
```

## Step 9: Set Up VPC Connector (Optional)

For better networking between Cloud Run and Redis:

```bash
# Create VPC connector
gcloud compute networks vpc-access connectors create marketing-connector \
  --region=$REGION \
  --range=10.8.0.0/28 \
  --network=default

# Update Cloud Run services to use VPC connector
gcloud run services update marketing-os-web \
  --vpc-connector marketing-connector \
  --region $REGION

gcloud run services update marketing-os-worker \
  --vpc-connector marketing-connector \
  --region $REGION
```

## Step 10: Set Up Monitoring

```bash
# Enable Cloud Monitoring
gcloud services enable monitoring.googleapis.com

# Create uptime check
gcloud monitoring uptime create web-health-check \
  --display-name="Marketing OS Health" \
  --resource-type=uptime-url \
  --monitored-resource="{url: $WEB_URL/api/campaigns}"
```

## Cost Estimation (Monthly)

**Minimal Production Setup:**
- Cloud Run Web (avg 2 instances): ~$15
- Cloud Run Worker (1 instance): ~$10
- Cloud SQL (db-f1-micro): ~$10
- Memorystore Redis (1GB): ~$30
- Vertex AI (Gemini): Pay per request (~$50-200 depending on usage)
- Networking: ~$5
- **Total: ~$120-250/month**

**Development Setup (to minimize costs):**
- Use Cloud Run with min-instances=0 (pay only when used)
- Use smallest Cloud SQL tier (db-f1-micro)
- Use Redis Basic tier 1GB
- Total: ~$40-60/month

## Local Development with Vertex AI

```bash
# Install dependencies
pip install -r requirements.txt

# Set up authentication
export GOOGLE_APPLICATION_CREDENTIALS=~/marketing-os-key.json
export GCP_PROJECT_ID=your-project-id
export GCP_LOCATION=us-central1

# For local database and Redis, still use local:
export DATABASE_URL=sqlite:///marketing_os.db
export REDIS_URL=redis://localhost:6379/0

# Run locally
python seed_data.py
redis-server  # Terminal 1
python worker.py  # Terminal 2
python run.py  # Terminal 3
```

## Security Best Practices

1. **Service Account Permissions**
   - Use principle of least privilege
   - Separate service accounts for different services
   - Regular audit of permissions

2. **Network Security**
   - Use VPC for internal communication
   - Cloud SQL uses private IP
   - Cloud Armor for DDoS protection

3. **Secrets Management**
   - Never commit credentials to git
   - Use Secret Manager for all secrets
   - Rotate secrets regularly

4. **Monitoring**
   - Set up alerting for errors
   - Monitor Vertex AI costs
   - Track database performance

## Troubleshooting

### Vertex AI Authentication Errors
```bash
# Verify service account has correct permissions
gcloud projects get-iam-policy $PROJECT_ID \
  --flatten="bindings[].members" \
  --filter="bindings.members:marketing-os-sa@$PROJECT_ID.iam.gserviceaccount.com"

# Should see: roles/aiplatform.user
```

### Cloud SQL Connection Issues
```bash
# Check Cloud SQL instance is running
gcloud sql instances list

# Test connection
gcloud sql connect marketing-os-db --user=postgres
```

### Redis Connection Issues
```bash
# Verify Redis is running
gcloud redis instances describe marketing-os-redis --region=$REGION

# Check VPC connector if using
gcloud compute networks vpc-access connectors describe marketing-connector \
  --region=$REGION
```

## Next Steps

- Set up CI/CD with Cloud Build
- Configure custom domain
- Implement authentication (Identity Platform)
- Set up logging aggregation
- Create staging environment
- Implement backup strategy

## Useful Commands

```bash
# View logs
gcloud run services logs read marketing-os-web --region=$REGION
gcloud run services logs read marketing-os-worker --region=$REGION

# Update service
gcloud run services update marketing-os-web \
  --set-env-vars "NEW_VAR=value" \
  --region $REGION

# Scale service
gcloud run services update marketing-os-web \
  --max-instances 20 \
  --region $REGION

# Delete everything (careful!)
gcloud run services delete marketing-os-web --region=$REGION
gcloud run services delete marketing-os-worker --region=$REGION
gcloud sql instances delete marketing-os-db
gcloud redis instances delete marketing-os-redis --region=$REGION
```

## Support Resources

- [Cloud Run Documentation](https://cloud.google.com/run/docs)
- [Vertex AI Documentation](https://cloud.google.com/vertex-ai/docs)
- [Cloud SQL Documentation](https://cloud.google.com/sql/docs)
- [Memorystore Documentation](https://cloud.google.com/memorystore/docs/redis)
