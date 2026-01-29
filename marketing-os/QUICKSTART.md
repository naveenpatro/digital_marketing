# QUICK START GUIDE - Marketing OS

Get your Marketing OS running in 5 minutes!

## Prerequisites Check

```bash
# Check Python version (need 3.11+)
python --version

# Check if Redis is installed
redis-cli --version

# If Redis not installed:
# macOS: brew install redis
# Ubuntu: sudo apt-get install redis-server
# Windows: Download from https://redis.io/download
```

## Installation Steps

### 1. Navigate to Project
```bash
cd marketing-os
```

### 2. Create Virtual Environment (Recommended)
```bash
python -m venv venv

# Activate it:
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Set Up Environment
```bash
# Copy example env file
cp .env.example .env

# Edit .env and add your GCP credentials
# nano .env

# Required for Vertex AI (optional - will use mock responses if not set):
# GCP_PROJECT_ID=your-gcp-project-id
# GCP_LOCATION=us-central1
# GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

**To get GCP credentials:**
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project (or use existing)
3. Enable Vertex AI API
4. Create a service account with "Vertex AI User" role
5. Download JSON key and set path in `GOOGLE_APPLICATION_CREDENTIALS`

**For development without GCP:**
The system will work with mock AI responses if you don't configure GCP credentials.

### 5. Seed Database
```bash
python seed_data.py
```

### 6. Start Redis (Terminal 1)
```bash
redis-server
```

### 7. Start Worker (Terminal 2)
```bash
# If using virtual environment, activate it first
python worker.py
```

### 8. Start Web Server (Terminal 3)
```bash
# If using virtual environment, activate it first
python run.py
```

### 9. Open Browser
```
http://localhost:5000
```

**Login:**
- Email: `demo@fashionhub.com`
- Password: `demo123`

## What to Try

1. **Create a Campaign**
   - Click "New Campaign"
   - Name: "Test Campaign"
   - Goal: "Increase sales by 20% through Facebook and Instagram ads"
   - Budget: 5000
   - Click "Create Campaign"

2. **Watch AI Agents Work**
   - Go to Dashboard
   - See "Agent Activity" update in real-time
   - Click on your campaign to see task progress

3. **Create Test Leads**
   ```bash
   curl -X POST http://localhost:5000/api/leads \
     -H "Content-Type: application/json" \
     -d '{
       "name": "Test User",
       "email": "test@example.com",
       "phone": "+1234567890",
       "source": "facebook",
       "metadata": {"cart_value": 2500, "page_visits": 4}
     }'
   ```

4. **View Leads**
   - Click "Leads" in navigation
   - Filter by Hot/Warm/Cold
   - See AI scoring in action

## Troubleshooting

### Redis Not Running
```bash
# Check if Redis is running
redis-cli ping

# Should return: PONG

# If not, start it:
redis-server
```

### Worker Not Processing Tasks
```bash
# Make sure worker is running
python worker.py

# Check for errors in terminal
```

### Database Issues
```bash
# Reset database
rm marketing_os.db
python seed_data.py
```

### Port Already in Use
```bash
# Change port in .env
FLASK_PORT=5001

# Or kill process using port 5000
# macOS/Linux:
lsof -ti:5000 | xargs kill -9
# Windows:
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

## Production Deployment

**Deploy to Google Cloud Platform:**

See `GCP_DEPLOYMENT.md` for complete guide to deploying on GCP with:
- Cloud Run (auto-scaling web and worker)
- Cloud SQL (managed PostgreSQL)
- Memorystore (managed Redis)
- Vertex AI (managed AI/ML)

Quick deploy:
```bash
# Build and deploy to Cloud Run
gcloud builds submit --tag gcr.io/PROJECT_ID/marketing-os-web
gcloud run deploy marketing-os-web \
  --image gcr.io/PROJECT_ID/marketing-os-web \
  --platform managed \
  --region us-central1
```

**Alternative deployments:**
1. **Use PostgreSQL**
   ```bash
   # In .env:
   DATABASE_URL=postgresql://user:pass@localhost/marketing_os
   ```

2. **Secure Redis**
   ```bash
   # Add password in redis.conf
   requirepass your-strong-password
   
   # Update .env:
   REDIS_URL=redis://:your-strong-password@localhost:6379/0
   ```

3. **Set Secret Key**
   ```bash
   # Generate strong secret
   python -c "import secrets; print(secrets.token_hex(32))"
   
   # Add to .env:
   SECRET_KEY=<generated-key>
   ```

4. **Disable Debug**
   ```bash
   # In .env:
   FLASK_DEBUG=False
   ```

5. **Use Production Server**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
   ```

## Next Steps

- **Production Deployment**: See `GCP_DEPLOYMENT.md` for Cloud Run deployment
- **Configure Vertex AI**: Add GCP credentials for real AI (not mock responses)  
- Customize `config/retail_rules.json` for your business
- Integrate real ad platform APIs (Facebook, Google)
- Implement proper authentication
- Add monitoring and logging

## Support

**Documentation:**
- `README.md` - Full project documentation
- `GCP_DEPLOYMENT.md` - Google Cloud deployment guide  
- `ARCHITECTURE.md` - System architecture details

Happy marketing! 🚀
