# Marketing OS - Autonomous Marketing Automation Platform

A multi-tenant marketing automation platform where AI agents autonomously plan, execute, and optimize digital marketing campaigns with minimal human intervention.

## 🌟 Features

**Tech Stack:**
- Backend: Python 3.11 + Flask
- Database: SQLite (dev) / PostgreSQL (prod)
- Queue: Redis + RQ for background tasks
- AI: Google Vertex AI (Gemini)
- Frontend: HTML + Tailwind CSS + Vanilla JS
- Cloud: Google Cloud Platform

**Multi-Agent System**: Specialized AI agents for different marketing tasks
  - **Orchestrator**: Decomposes goals into actionable steps
  - **Research**: Analyzes audiences and competitors
  - **Content**: Generates ad copy, emails, and social posts
  - **Compliance**: Validates content against brand guidelines
  - **Campaign**: Launches campaigns on ad platforms
  - **Lead**: Scores and routes leads automatically

- **Domain-Agnostic Design**: Works for retail, schools, hospitals, banks via JSON configs
- **Event-Driven Architecture**: Agents communicate via Redis task queues
- **Multi-Tenancy**: Complete data isolation between tenants
- **Real-Time Dashboard**: Live updates on agent activity and campaign performance

## 🏗️ Architecture

```
┌─────────────────┐
│   Flask Web UI  │
└────────┬────────┘
         │
    ┌────┴────┐
    │  REST   │
    │   API   │
    └────┬────┘
         │
    ┌────┴──────────┐
    │  SQLAlchemy   │
    │   (Models)    │
    └───────────────┘
         │
    ┌────┴────┐
    │  Redis  │◄─────┐
    │  Queue  │      │
    └────┬────┘      │
         │           │
    ┌────┴────┐      │
    │   RQ    │      │
    │ Worker  │      │
    └────┬────┘      │
         │           │
    ┌────┴────────┐  │
    │ AI Agents   │──┘
    │ (Orchestrate│
    │  Research   │
    │  Content    │
    │  Compliance │
    │  Campaign   │
    │  Lead)      │
    └─────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Redis server
- PostgreSQL (production) or SQLite (development)
- Google Cloud Platform account with Vertex AI enabled (optional - will use mock responses if not configured)

### Installation

1. **Clone and navigate to the project:**
```bash
cd marketing-os
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables:**
```bash
# Create .env file
cat > .env << EOF
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///marketing_os.db
REDIS_URL=redis://localhost:6379/0
GCP_PROJECT_ID=your-gcp-project-id
GCP_LOCATION=us-central1
VERTEX_AI_MODEL=gemini-pro
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
FLASK_DEBUG=True
EOF
```

4. **Start Redis (in a separate terminal):**
```bash
redis-server
```

5. **Seed the database:**
```bash
python seed_data.py
```

6. **Start the worker (in a separate terminal):**
```bash
python worker.py
```

7. **Start the Flask app:**
```bash
python run.py
```

8. **Open your browser:**
```
http://localhost:5000
```

**Login credentials:**
- Email: `demo@fashionhub.com`
- Password: `demo123`

## 📖 Usage Guide

### Creating a Campaign

1. Navigate to **Dashboard** → **New Campaign**
2. Fill in:
   - **Name**: Campaign identifier
   - **Goal**: Business objective (be specific!)
   - **Budget**: Total campaign budget
   - **Dates**: Optional start/end dates
3. Click **Create Campaign**
4. Watch AI agents work on your campaign in real-time!

**Example Goal:**
```
Increase Diwali sales by 50% compared to last year through 
targeted digital marketing across Facebook, Instagram, and Google. 
Focus on festive collections with emphasis on traditional wear.
```

### Workflow Example

When you create a campaign:

1. **Orchestrator Agent** breaks down your goal into 5-7 steps
2. **Research Agent** analyzes target audience and competitors
3. **Content Agent** generates 10+ ad copy variants
4. **Compliance Agent** reviews content for brand guidelines
5. **Campaign Agent** launches on configured platforms (Facebook, Google, etc.)
6. **Lead Agent** scores incoming leads and routes them appropriately

### API Endpoints

#### Campaigns

```bash
# Create campaign
POST /api/campaigns
{
  "name": "Summer Sale",
  "goal": "Increase summer sales by 30%",
  "budget": 5000.00,
  "start_date": "2024-06-01",
  "end_date": "2024-06-30"
}

# List campaigns
GET /api/campaigns

# Get campaign details
GET /api/campaigns/:id
```

#### Leads

```bash
# Create lead
POST /api/leads
{
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+1234567890",
  "source": "facebook",
  "campaign_id": 1,
  "metadata": {
    "cart_value": 2500,
    "page_visits": 4
  }
}

# List leads (with filters)
GET /api/leads?status=hot&campaign_id=1
```

#### Tasks

```bash
# Get recent agent activity
GET /api/tasks/recent?limit=20
```

## 🎯 Configuration

### Tenant Configuration

Each tenant has a JSON config that controls all business logic:

```json
{
  "tenant_type": "retail",
  "business_name": "FashionHub",
  "product_category": "fashion_apparel",
  "brand_guidelines": {
    "tone": ["trendy", "friendly", "urgent"],
    "avoid_terms": ["cheap", "fake", "guaranteed"]
  },
  "compliance_rules": {
    "mandatory_disclosure": "Terms & conditions apply.",
    "blacklisted_terms": ["100% discount", "free money"]
  },
  "lead_scoring": {
    "criteria": [
      {"field": "cart_value", "threshold": 2000, "score": 30},
      {"field": "page_visits", "threshold": 3, "score": 25}
    ],
    "hot_threshold": 70,
    "warm_threshold": 40
  },
  "channels": ["facebook", "instagram", "google_search"]
}
```

### Adding New Domains

To add support for schools, hospitals, or other domains:

1. Create a new config JSON in `config/` directory
2. Customize:
   - `tenant_type`
   - `brand_guidelines`
   - `compliance_rules`
   - `lead_scoring` criteria
   - Available `channels`
3. No code changes required!

## 🧪 Testing

### Manual Testing

1. Create a campaign via UI
2. Monitor dashboard for agent activity
3. Check campaign detail page for task progress
4. Verify leads are scored correctly

### API Testing with curl

```bash
# Create campaign
curl -X POST http://localhost:5000/api/campaigns \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Campaign",
    "goal": "Test AI agents",
    "budget": 1000
  }'

# Get campaigns
curl http://localhost:5000/api/campaigns
```

## 📊 Database Schema

### Tables

- **tenants**: Business organizations
- **campaigns**: Marketing campaigns
- **leads**: Potential customers
- **tasks**: Agent work items

See `app/models.py` for detailed schema.

## 🔧 Development

### Project Structure

```
marketing-os/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── models.py            # Database models
│   ├── agents/              # AI agent classes
│   │   ├── base.py
│   │   ├── orchestrator.py
│   │   ├── research.py
│   │   ├── content.py
│   │   ├── compliance.py
│   │   ├── campaign.py
│   │   └── lead.py
│   ├── routes/
│   │   ├── api.py           # REST endpoints
│   │   └── web.py           # HTML pages
│   ├── services/
│   │   ├── llm.py           # OpenAI wrapper
│   │   └── queue.py         # Redis/RQ wrapper
│   └── templates/           # Jinja2 templates
├── config/
│   └── retail_rules.json    # Domain config
├── worker.py                # Background task processor
├── run.py                   # App entry point
├── seed_data.py             # Sample data
└── requirements.txt
```

### Adding New Agents

1. Create new file in `app/agents/`
2. Inherit from `BaseAgent`
3. Implement `execute()` method
4. Register in `worker.py` AGENT_CLASSES dict

## 🚢 Deployment

### Production Checklist

- [ ] Set strong `SECRET_KEY`
- [ ] Use PostgreSQL instead of SQLite
- [ ] Configure Redis with persistence
- [ ] Set `FLASK_DEBUG=False`
- [ ] Add authentication (replace hardcoded credentials)
- [ ] Set up monitoring and logging
- [ ] Configure firewall rules
- [ ] Use environment-specific configs

### Deploy to Cloud Run

1. Create `Dockerfile`
2. Build and push image
3. Deploy to Cloud Run
4. Set environment variables
5. Connect to Cloud SQL (PostgreSQL)
6. Use Cloud Memorystore (Redis)

## 🤝 Contributing

This is an MVP/demo project. For production use:

1. Implement proper authentication (JWT, OAuth)
2. Add user management
3. Integrate real ad platform APIs (Facebook, Google)
4. Add comprehensive error handling
5. Implement rate limiting
6. Add unit and integration tests
7. Set up CI/CD pipeline

## 📝 License

MIT License - feel free to use for learning and commercial projects.

## 🆘 Troubleshooting

### Redis Connection Error

```bash
# Start Redis
redis-server

# Verify it's running
redis-cli ping  # Should return PONG
```

### Worker Not Processing Tasks

```bash
# Check if worker is running
ps aux | grep worker

# Restart worker
python worker.py
```

### Database Errors

```bash
# Reset database
rm marketing_os.db
python seed_data.py
```

## 📧 Support

For issues or questions, check the code comments or create an issue.

---

**Built with ❤️ using Flask, Redis, and OpenAI**
