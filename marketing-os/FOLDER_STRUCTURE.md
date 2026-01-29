# Marketing OS - Complete Folder Structure

## 📁 Project Location

**Your project is here:**
```
/mnt/user-data/outputs/marketing-os/
```

## 🗂️ Complete Folder Structure

```
marketing-os/
│
├── 📄 README.md                          # Main project documentation
├── 📄 QUICKSTART.md                      # 5-minute setup guide
├── 📄 ARCHITECTURE.md                    # System architecture details
├── 📄 GCP_DEPLOYMENT.md                  # Google Cloud deployment guide
├── 📄 OPENAI_TO_VERTEX_MIGRATION.md      # Migration guide
├── 📄 VERTEX_AI_CHANGES.md               # Summary of Vertex AI changes
├── 📄 requirements.txt                   # Python dependencies
├── 📄 .env.example                       # Environment variables template
├── 📄 .gitignore                         # Git ignore rules
│
├── 🐍 run.py                             # Flask app entry point (START HERE)
├── 🐍 worker.py                          # RQ background worker process
├── 🐍 seed_data.py                       # Database seeding script
├── 🐍 verify_setup.py                    # Installation verification script
│
├── 📁 app/                               # Main application code
│   │
│   ├── 🐍 __init__.py                    # Flask app factory
│   ├── 🐍 models.py                      # Database models (Tenant, Campaign, Lead, Task)
│   │
│   ├── 📁 agents/                        # AI Agent classes (CORE LOGIC)
│   │   ├── 🐍 base.py                    # BaseAgent parent class
│   │   ├── 🐍 orchestrator.py            # Decomposes goals into tasks
│   │   ├── 🐍 research.py                # Audience & competitor research
│   │   ├── 🐍 content.py                 # Ad copy & content generation
│   │   ├── 🐍 compliance.py              # Content validation
│   │   ├── 🐍 campaign.py                # Campaign launching
│   │   └── 🐍 lead.py                    # Lead scoring & routing
│   │
│   ├── 📁 services/                      # Shared services
│   │   ├── 🐍 llm.py                     # Vertex AI wrapper (LLM calls)
│   │   └── 🐍 queue.py                   # Redis/RQ wrapper (task queue)
│   │
│   ├── 📁 routes/                        # Web & API endpoints
│   │   ├── 🐍 web.py                     # HTML page routes (dashboard, campaigns, leads)
│   │   └── 🐍 api.py                     # REST API endpoints (Flask-RESTX)
│   │
│   └── 📁 templates/                     # Jinja2 HTML templates
│       ├── 📄 base.html                  # Base template with navigation
│       ├── 📄 login.html                 # Login page
│       ├── 📄 dashboard.html             # Main dashboard
│       ├── 📄 campaign_create.html       # Campaign creation form
│       ├── 📄 campaign_detail.html       # Campaign detail page
│       └── 📄 leads.html                 # Leads listing page
│
└── 📁 config/                            # Business configuration
    └── 📄 retail_rules.json              # Retail domain configuration (sample)
```

## 📊 File Count by Type

- **Python Files**: 17 files
  - Entry points: 3 (run.py, worker.py, seed_data.py)
  - App core: 2 (__init__.py, models.py)
  - Agents: 7 files
  - Services: 2 files
  - Routes: 2 files
  - Utilities: 1 (verify_setup.py)

- **HTML Templates**: 6 files
- **Configuration**: 1 JSON file
- **Documentation**: 6 Markdown files
- **Config Files**: 3 (.env.example, .gitignore, requirements.txt)

**Total: 33 files**

## 🎯 Key Files Explained

### Entry Points (Start Here!)

| File | Purpose | Run Command |
|------|---------|-------------|
| `run.py` | Start Flask web server | `python run.py` |
| `worker.py` | Start background task worker | `python worker.py` |
| `seed_data.py` | Populate sample data | `python seed_data.py` |

### Core Application Files

| File | What It Does |
|------|-------------|
| `app/__init__.py` | Creates Flask app, initializes database, registers routes |
| `app/models.py` | Defines database tables (Tenant, Campaign, Lead, Task) |
| `app/services/llm.py` | **Handles all Vertex AI calls** ⭐ |
| `app/services/queue.py` | Handles Redis task queue |

### AI Agents (The Magic!)

| Agent File | Responsibility |
|-----------|----------------|
| `agents/base.py` | Parent class - shared functionality |
| `agents/orchestrator.py` | Breaks goals into steps, coordinates other agents |
| `agents/research.py` | Analyzes audiences and competitors |
| `agents/content.py` | Generates ad copy, emails, social posts |
| `agents/compliance.py` | Validates content against rules |
| `agents/campaign.py` | Launches campaigns (mocks ad platform APIs) |
| `agents/lead.py` | Scores leads and routes them |

### Web Interface

| File | What It Shows |
|------|--------------|
| `routes/web.py` | Python code for HTML pages |
| `routes/api.py` | Python code for REST API |
| `templates/dashboard.html` | Main dashboard UI |
| `templates/campaign_create.html` | Campaign creation form |
| `templates/campaign_detail.html` | Campaign progress tracker |
| `templates/leads.html` | Leads management page |

### Configuration

| File | Purpose |
|------|---------|
| `config/retail_rules.json` | Business rules (tone, compliance, scoring) |
| `.env.example` | Template for environment variables |
| `requirements.txt` | Python package dependencies |

## 🔍 Where to Find Specific Code

### "Where is the Vertex AI integration?"
→ **`app/services/llm.py`** (line 1-214)

### "Where are the AI agents?"
→ **`app/agents/`** folder (7 files, ~2,000 lines total)

### "Where is the database schema?"
→ **`app/models.py`** (lines 1-186)

### "Where are the API endpoints?"
→ **`app/routes/api.py`** (lines 1-230)

### "Where are the HTML pages?"
→ **`app/templates/`** folder (6 HTML files)

### "Where is the business logic configuration?"
→ **`config/retail_rules.json`** (JSON file with all rules)

## 📝 Generated at Runtime

These files are created when you run the app:

```
marketing-os/
├── 📊 marketing_os.db        # SQLite database (after running seed_data.py)
├── 📁 migrations/             # Database migrations (if using Flask-Migrate)
├── 📁 __pycache__/            # Python bytecode cache
└── 📄 .env                    # Your actual environment variables (create from .env.example)
```

## 🚀 How Files Work Together

### When you create a campaign:

1. **User fills form** → `templates/campaign_create.html`
2. **Form submits** → `routes/api.py` (POST /api/campaigns)
3. **Creates DB records** → `models.py` (Campaign, Task)
4. **Queues task** → `services/queue.py` → Redis
5. **Worker picks up** → `worker.py`
6. **Runs agent** → `agents/orchestrator.py`
7. **Calls Vertex AI** → `services/llm.py`
8. **Creates more tasks** → Other agents execute
9. **Updates displayed** → `templates/dashboard.html` (real-time)

### Data Flow:
```
User → Templates → Routes → Models → Database
                      ↓
                   Queue → Worker → Agents → LLM Service → Vertex AI
```

## 📂 How to Navigate

### To modify business rules:
```
config/retail_rules.json
```

### To modify AI behavior:
```
app/agents/*.py
```

### To modify Vertex AI integration:
```
app/services/llm.py
```

### To modify UI:
```
app/templates/*.html
```

### To modify API:
```
app/routes/api.py
```

### To modify database:
```
app/models.py
```

## 🎨 Code Organization Principles

### 1. **Separation of Concerns**
- Agents = Business logic
- Services = External integrations
- Routes = Web interface
- Models = Data structure

### 2. **Domain-Agnostic**
- No hardcoded business logic
- All rules in `config/*.json`
- Same code for retail, schools, hospitals

### 3. **Event-Driven**
- Agents don't call each other directly
- Everything goes through queue
- Loosely coupled architecture

## 💡 Quick Reference

### To run the app:
```bash
cd /mnt/user-data/outputs/marketing-os
python run.py
```

### To run the worker:
```bash
cd /mnt/user-data/outputs/marketing-os
python worker.py
```

### To seed database:
```bash
cd /mnt/user-data/outputs/marketing-os
python seed_data.py
```

### To verify installation:
```bash
cd /mnt/user-data/outputs/marketing-os
python verify_setup.py
```

## 📍 Absolute Paths

All files are located under:
```
/mnt/user-data/outputs/marketing-os/
```

For example:
- Main app: `/mnt/user-data/outputs/marketing-os/run.py`
- LLM service: `/mnt/user-data/outputs/marketing-os/app/services/llm.py`
- Orchestrator: `/mnt/user-data/outputs/marketing-os/app/agents/orchestrator.py`
- Dashboard: `/mnt/user-data/outputs/marketing-os/app/templates/dashboard.html`

## 🎯 Next Steps

1. **Explore the code**:
   ```bash
   cd /mnt/user-data/outputs/marketing-os
   ls -la
   ```

2. **Read a file**:
   ```bash
   cat app/services/llm.py
   ```

3. **Run the app**:
   ```bash
   python run.py
   ```

That's the complete folder structure! Everything is ready to use.
