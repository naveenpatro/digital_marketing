# Vertex AI Integration - Changes Summary

## What Changed

The Marketing OS now uses **Google Vertex AI (Gemini)** instead of OpenAI for all LLM functionality.

## Files Modified

### 1. `app/services/llm.py` ⭐ MAIN CHANGE
**Changes:**
- Replaced OpenAI SDK with Vertex AI SDK
- Updated authentication from API key to GCP service account
- Modified prompt structure (Gemini doesn't use system/user roles)
- Changed model from `gpt-4` to `gemini-pro`

**Before:**
```python
from openai import OpenAI
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
```

**After:**
```python
from vertexai.preview.generative_models import GenerativeModel
import vertexai
vertexai.init(project=project_id, location=location)
client = GenerativeModel('gemini-pro')
```

### 2. `requirements.txt`
**Removed:** `openai==1.3.0`  
**Added:** `google-cloud-aiplatform==1.38.0`

### 3. `.env.example`
**Removed:**
```bash
OPENAI_API_KEY=your-openai-api-key-here
```

**Added:**
```bash
GCP_PROJECT_ID=your-gcp-project-id
GCP_LOCATION=us-central1
VERTEX_AI_MODEL=gemini-pro
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

### 4. Documentation Updates
- `README.md` - Updated tech stack and setup instructions
- `QUICKSTART.md` - Added GCP setup steps
- Created `GCP_DEPLOYMENT.md` - Complete Cloud Run deployment guide
- Created `OPENAI_TO_VERTEX_MIGRATION.md` - Migration guide

## New Files

1. **`GCP_DEPLOYMENT.md`** - Step-by-step guide to deploy on Google Cloud:
   - Cloud Run setup
   - Cloud SQL configuration
   - Memorystore Redis
   - Vertex AI setup
   - Service account creation
   - Cost estimates

2. **`OPENAI_TO_VERTEX_MIGRATION.md`** - Technical migration guide:
   - Detailed code changes
   - Cost comparison
   - Performance benchmarks
   - Security differences

## What Stayed the Same

✅ **All business logic unchanged:**
- Agent classes (Orchestrator, Research, Content, Compliance, Campaign, Lead)
- Database models
- API endpoints
- Web routes
- HTML templates
- Worker process
- Queue system

✅ **Same functionality:**
- Multi-agent workflows
- Domain-agnostic config
- Multi-tenancy
- Real-time dashboard
- Lead scoring
- Campaign automation

## How to Use

### Option 1: With Vertex AI (Real AI)

```bash
# 1. Set up GCP credentials
export GCP_PROJECT_ID=your-project-id
export GCP_LOCATION=us-central1
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run application
python run.py
```

### Option 2: Without GCP (Mock Mode)

```bash
# Just don't set GCP variables - system will use mock responses
pip install -r requirements.txt
python run.py
```

## Benefits

### Cost
- **97% cheaper** than OpenAI GPT-4
- Gemini Pro: ~$0.001/1K tokens vs GPT-4: ~$0.03/1K tokens

### Performance
- **Faster** when deployed in same GCP region
- **Larger context**: 32K tokens vs 8K tokens

### Security
- Data stays in your GCP project
- Choose your own region
- Full audit logs
- IAM-based access control

### Integration
- Native GCP integration
- Unified billing
- VPC networking
- Cloud Monitoring

## Quick Setup (5 minutes)

### Local Development
```bash
# 1. Install
git clone <repo>
cd marketing-os
pip install -r requirements.txt

# 2. Seed database
python seed_data.py

# 3. Run (with mock AI)
redis-server &
python worker.py &
python run.py
```

### Production on GCP
```bash
# See GCP_DEPLOYMENT.md for full guide

# Quick version:
gcloud builds submit --tag gcr.io/PROJECT_ID/marketing-os-web
gcloud run deploy marketing-os-web \
  --image gcr.io/PROJECT_ID/marketing-os-web \
  --set-env-vars GCP_PROJECT_ID=PROJECT_ID
```

## Testing

All existing tests still work. To test Vertex AI specifically:

```bash
# Set GCP credentials
export GCP_PROJECT_ID=test-project
export GOOGLE_APPLICATION_CREDENTIALS=service-account-key.json

# Run tests
python -m pytest tests/

# Or test individual agent
python -c "
from app import create_app
from app.agents.content import ContentAgent

app = create_app()
with app.app_context():
    agent = ContentAgent(1, {'business_name': 'Test'})
    result = agent.execute({
        'campaign_id': 1,
        'description': 'Generate test ad'
    })
    print(result)
"
```

## Migration Effort

If you were using the OpenAI version:

- **Code changes**: Already done for you ✅
- **Environment setup**: 10-15 minutes
- **GCP setup** (first time): 1-2 hours
- **Testing**: 30 minutes
- **Total**: 2-3 hours

## Cost Estimate

### Development (Mock Mode)
- $0 - Uses mock responses
- Only local Redis + SQLite

### Development (Real Vertex AI)
- ~$1-5/month - Minimal AI usage
- Local Redis + SQLite

### Production (GCP)
- Cloud Run: $15-25/month
- Cloud SQL: $10-50/month
- Memorystore: $30/month
- Vertex AI: $10-100/month (usage-based)
- **Total: ~$65-205/month**

## Support

- **Full documentation**: `README.md`
- **Quick start**: `QUICKSTART.md`
- **GCP deployment**: `GCP_DEPLOYMENT.md`
- **Migration guide**: `OPENAI_TO_VERTEX_MIGRATION.md`
- **Architecture**: `ARCHITECTURE.md`

## Next Steps

1. **Try it locally** (5 min):
   ```bash
   pip install -r requirements.txt
   python seed_data.py
   python run.py
   ```

2. **Set up GCP** (optional, 1-2 hours):
   - Follow `GCP_DEPLOYMENT.md`
   - Get service account key
   - Test with real Vertex AI

3. **Deploy to production**:
   - Use Cloud Run
   - Enable auto-scaling
   - Set up monitoring

## Questions?

See documentation files or check the code comments. All agent classes have detailed docstrings explaining how they work with Vertex AI.
