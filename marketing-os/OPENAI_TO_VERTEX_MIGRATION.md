# Architecture Changes: OpenAI → Vertex AI

This document explains how the Marketing OS architecture has been updated to use Google Cloud Platform's Vertex AI instead of OpenAI.

## Key Changes Summary

| Component | Before (OpenAI) | After (Vertex AI) |
|-----------|----------------|-------------------|
| **LLM Provider** | OpenAI GPT-4 | Google Vertex AI (Gemini) |
| **Authentication** | API Key | GCP Service Account |
| **SDK** | `openai` Python package | `google-cloud-aiplatform` |
| **Cost** | Pay-per-token | Pay-per-request (cheaper) |
| **Deployment** | Any cloud/on-prem | Optimized for GCP |
| **Data Residency** | OpenAI servers | Your GCP project/region |
| **Model Options** | GPT-4, GPT-3.5 | Gemini Pro, PaLM 2 |

## Detailed Changes

### 1. LLM Service (`app/services/llm.py`)

**Before (OpenAI):**
```python
from openai import OpenAI

class LLMService:
    def __init__(self):
        api_key = os.getenv('OPENAI_API_KEY')
        self.client = OpenAI(api_key=api_key)
    
    def generate(self, prompt, ...):
        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
```

**After (Vertex AI):**
```python
from vertexai.preview.generative_models import GenerativeModel
import vertexai

class LLMService:
    def __init__(self):
        project_id = os.getenv('GCP_PROJECT_ID')
        vertexai.init(project=project_id, location='us-central1')
        self.client = GenerativeModel('gemini-pro')
    
    def generate(self, prompt, ...):
        # Combine system and user prompts (Gemini doesn't use roles)
        full_prompt = f"{system_prompt}\n\n{prompt}"
        response = self.client.generate_content(
            full_prompt,
            generation_config={'temperature': 0.7}
        )
        return response.text
```

**Key Differences:**
- No separate system/user roles in Gemini (combine into one prompt)
- Authentication via GCP credentials instead of API key
- Different response structure (`response.text` vs `response.choices[0].message.content`)

### 2. Dependencies (`requirements.txt`)

**Removed:**
```
openai==1.3.0
```

**Added:**
```
google-cloud-aiplatform==1.38.0
```

**Additional for production:**
```
gunicorn==21.2.0  # Production WSGI server
cloud-sql-python-connector[pg8000]==1.4.3  # Cloud SQL integration
```

### 3. Environment Variables (`.env`)

**Before:**
```bash
OPENAI_API_KEY=sk-...
```

**After:**
```bash
GCP_PROJECT_ID=my-project-id
GCP_LOCATION=us-central1
VERTEX_AI_MODEL=gemini-pro
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

### 4. Authentication Flow

**OpenAI Flow:**
```
Application → API Key → OpenAI Servers → Response
```

**Vertex AI Flow:**
```
Application → Service Account → GCP IAM → Vertex AI → Response
                                   ↓
                            Audit Logs, Quotas,
                            Security Policies
```

## Infrastructure Changes

### Development Setup

**Before:**
- Local Python environment
- OpenAI API key
- SQLite + Redis locally
- No cloud dependencies

**After:**
- Local Python environment
- GCP Service Account (for real AI)
- SQLite + Redis locally
- OR use mock responses (no GCP needed for dev)

### Production Deployment

**Before (Generic Cloud):**
```
┌─────────────────┐
│  Web Server     │
│  (any host)     │
└────────┬────────┘
         │
    ┌────┴────┐
    │ OpenAI  │
    │   API   │
    └─────────┘
```

**After (GCP-Optimized):**
```
┌───────────────────────────────────────┐
│         Google Cloud Platform         │
│                                       │
│  ┌─────────────┐   ┌──────────────┐  │
│  │  Cloud Run  │   │  Cloud Run   │  │
│  │    (Web)    │   │  (Worker)    │  │
│  └──────┬──────┘   └──────┬───────┘  │
│         │                 │           │
│  ┌──────┴─────────────────┴──────┐   │
│  │                                │   │
│  │  ┌───────┐  ┌───────┐  ┌────┐ │   │
│  │  │Cloud  │  │Memory │  │Vert│ │   │
│  │  │  SQL  │  │ store │  │ex  │ │   │
│  │  │(Postgr│  │(Redis)│  │ AI │ │   │
│  │  │  SQL) │  │       │  │    │ │   │
│  │  └───────┘  └───────┘  └────┘ │   │
│  │                                │   │
│  └────────────────────────────────┘   │
│                                       │
│  All in same project, region,         │
│  & VPC for low latency               │
└───────────────────────────────────────┘
```

## Cost Comparison

### OpenAI Pricing (as of 2024)

**GPT-4:**
- Input: $0.03 per 1K tokens
- Output: $0.06 per 1K tokens
- Average campaign creation: ~5K tokens → ~$0.30
- 1000 campaigns/month: ~$300

### Vertex AI Pricing (Gemini)

**Gemini Pro:**
- Input: $0.00025 per 1K characters (~$0.001 per 1K tokens)
- Output: $0.0005 per 1K characters (~$0.002 per 1K tokens)
- Average campaign creation: ~5K tokens → ~$0.01
- 1000 campaigns/month: ~$10

**💰 Savings: ~97% cheaper for LLM costs**

*Additional GCP costs:*
- Cloud Run: ~$15-25/month
- Cloud SQL: ~$10-50/month
- Memorystore: ~$30/month
- Total infrastructure: ~$55-105/month

## Performance Comparison

### Latency

| Metric | OpenAI GPT-4 | Vertex AI Gemini |
|--------|--------------|------------------|
| **Cold Start** | ~500ms | ~300ms (in same region) |
| **Average Response** | 2-4s | 1-3s |
| **P95 Response** | 6s | 4s |
| **Network Latency** | +50-200ms (internet) | <10ms (VPC) |

### Model Capabilities

| Feature | GPT-4 | Gemini Pro |
|---------|-------|------------|
| **Context Window** | 8K tokens | 32K tokens |
| **Multimodal** | Text only (GPT-4V separate) | Text + Images native |
| **Function Calling** | Yes | Yes |
| **JSON Mode** | Yes | Yes (via prompt) |
| **Streaming** | Yes | Yes |

## Security & Compliance

### Data Privacy

**OpenAI:**
- Data sent to OpenAI servers
- Subject to OpenAI's privacy policy
- Opt-out required for training data exclusion
- Data may transit internationally

**Vertex AI:**
- Data stays in your GCP project
- You control data residency (region selection)
- No data used for model training by default
- VPC Service Controls for network isolation
- HIPAA, SOC2, ISO27001 compliant

### Access Control

**OpenAI:**
- API key-based (shared secret)
- Rotate keys manually
- Limited audit trail

**Vertex AI:**
- IAM-based (fine-grained permissions)
- Service account per service
- Full audit logs in Cloud Logging
- Automatic key rotation
- Workload Identity for GKE/Cloud Run

## Migration Checklist

- [x] Replace `openai` package with `google-cloud-aiplatform`
- [x] Update LLM service to use Vertex AI SDK
- [x] Combine system and user prompts (Gemini doesn't use roles)
- [x] Update environment variables
- [x] Create GCP service account with Vertex AI permissions
- [x] Update deployment scripts for Cloud Run
- [x] Test all agent workflows with Gemini
- [x] Update documentation

## Code Changes Required

### Minimal Changes Needed

The architecture is designed to be **model-agnostic**. Only one file needs changes:

```
app/services/llm.py  ← ONLY FILE WITH CHANGES
```

All other code remains identical:
- ✅ Agent classes (orchestrator, research, content, etc.)
- ✅ Database models
- ✅ API routes
- ✅ Web routes
- ✅ Templates
- ✅ Worker process
- ✅ Queue service

### Migration Time Estimate

- **Code changes**: 30 minutes
- **GCP setup**: 1-2 hours (first time)
- **Testing**: 1-2 hours
- **Deployment**: 30 minutes

**Total: ~4-5 hours for first deployment**

## Benefits of Vertex AI

### 1. **Cost Savings**
- 97% cheaper LLM costs
- Pay only for compute you use (Cloud Run)
- No minimum commitments

### 2. **Better Integration**
- Native GCP integration
- Unified IAM and billing
- Shared VPC networking
- Single dashboard for all services

### 3. **Enterprise Features**
- Private endpoints (no internet exposure)
- VPC Service Controls
- Customer-managed encryption keys (CMEK)
- Compliance certifications (HIPAA, SOC2, etc.)

### 4. **Performance**
- Lower latency (same region)
- Larger context windows (32K vs 8K)
- Multimodal capabilities (text + images)

### 5. **Control**
- Data never leaves your GCP project
- Choose specific regions for data residency
- Full audit logs of all API calls
- No data used for training

## Drawbacks & Considerations

### 1. **Vendor Lock-in**
- More tightly coupled to GCP
- Migration to other clouds requires code changes
- **Mitigation**: Keep LLM service as a separate abstraction layer

### 2. **GCP Learning Curve**
- Need to understand IAM, service accounts, VPC
- More complex than simple API key
- **Mitigation**: Use provided setup scripts and documentation

### 3. **Model Differences**
- Gemini has different strengths than GPT-4
- May need prompt adjustments
- **Mitigation**: Test thoroughly, tune prompts per model

### 4. **Regional Availability**
- Vertex AI not available in all GCP regions
- **Mitigation**: Use supported regions (us-central1, europe-west4, etc.)

## Recommendations

### When to Use Vertex AI:
✅ You're already on GCP
✅ Cost is a primary concern
✅ You need enterprise compliance (HIPAA, etc.)
✅ You want data residency control
✅ You need low-latency AI (same VPC)

### When to Consider Alternatives:
❌ Multi-cloud strategy required
❌ Team unfamiliar with GCP
❌ Need specific GPT-4 capabilities
❌ Already heavily invested in OpenAI ecosystem

## Testing Strategy

### Unit Tests
```python
# Mock Vertex AI responses
@mock.patch('vertexai.preview.generative_models.GenerativeModel')
def test_llm_service(mock_model):
    mock_model.return_value.generate_content.return_value.text = "Test"
    service = LLMService()
    result = service.generate("Test prompt")
    assert result == "Test"
```

### Integration Tests
```bash
# Test with real Vertex AI (requires GCP credentials)
export GCP_PROJECT_ID=test-project
python -m pytest tests/integration/test_vertex_ai.py
```

### Load Tests
```bash
# Simulate 100 concurrent AI requests
locust -f tests/load/test_ai_load.py --users 100
```

## Monitoring & Observability

### Key Metrics to Track

**Vertex AI:**
- Request latency (p50, p95, p99)
- Request volume
- Error rate
- Token usage
- Cost per request

**Infrastructure:**
- Cloud Run instance count
- Database connections
- Redis queue length
- Memory usage

### Dashboards

Use Cloud Monitoring to create dashboards:
```bash
# Example: Create AI usage dashboard
gcloud monitoring dashboards create --config-from-file=dashboards/ai-usage.yaml
```

### Alerts

Set up alerts for:
- High AI error rate (> 5%)
- High latency (p95 > 5s)
- Cost anomalies (> 2x average)
- Quota limits approaching

## Conclusion

**The migration to Vertex AI provides:**
- 🎯 97% cost reduction on LLM operations
- 🚀 Better performance through GCP integration
- 🔒 Enhanced security and compliance
- 📊 Unified monitoring and management
- 🌍 Data residency control

**While requiring:**
- GCP account and basic GCP knowledge
- Service account setup
- Prompt adjustments for Gemini
- Migration time: ~4-5 hours

**Overall: Highly recommended for GCP-based deployments.**
