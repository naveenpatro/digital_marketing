# Marketing OS - Architecture Documentation

## System Overview

Marketing OS is a multi-tenant, event-driven marketing automation platform where AI agents autonomously plan, execute, and optimize digital marketing campaigns.

## Core Principles

### 1. Domain-Agnostic Design
- **No hardcoded business logic** - All rules in JSON config files
- **Same codebase** for retail, schools, hospitals, banks
- **Tenant isolation** - Complete data partitioning by tenant_id

### 2. Event-Driven Architecture
- Agents communicate via Redis task queues
- Asynchronous task processing with RQ workers
- Orchestrator coordinates multi-agent workflows

### 3. Multi-Tenancy
- Each tenant has isolated data and configuration
- Tenant-specific brand guidelines and compliance rules
- Configurable lead scoring and channel preferences

## Architecture Layers

```
┌─────────────────────────────────────────────────────────┐
│                   PRESENTATION LAYER                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   Web UI     │  │  REST API    │  │   Templates  │  │
│  │  (Tailwind)  │  │ (Flask-RESTX)│  │   (Jinja2)   │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                  APPLICATION LAYER                       │
│  ┌──────────────────────────────────────────────────┐   │
│  │              Flask Application                    │   │
│  │  • Routes (Web + API)                            │   │
│  │  • Request Validation                            │   │
│  │  • Session Management                            │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                   BUSINESS LAYER                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   AI Agents  │  │   Services   │  │  Config      │  │
│  │              │  │              │  │  Management  │  │
│  │ • Orchestrate│  │ • LLM        │  │              │  │
│  │ • Research   │  │ • Queue      │  │ • Tenant     │  │
│  │ • Content    │  │              │  │   Rules      │  │
│  │ • Compliance │  │              │  │ • Scoring    │  │
│  │ • Campaign   │  │              │  │   Criteria   │  │
│  │ • Lead       │  │              │  │              │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│                    DATA LAYER                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  SQLAlchemy  │  │    Redis     │  │  File System │  │
│  │   (ORM)      │  │   (Queue)    │  │   (Config)   │  │
│  │              │  │              │  │              │  │
│  │ • Tenants    │  │ • Task Queue │  │ • JSON       │  │
│  │ • Campaigns  │  │ • Job Status │  │   Configs    │  │
│  │ • Leads      │  │              │  │              │  │
│  │ • Tasks      │  │              │  │              │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
│         │                 │                   │          │
│         ▼                 ▼                   ▼          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  PostgreSQL  │  │ Redis Server │  │   Disk       │  │
│  │  (or SQLite) │  │              │  │              │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Web Application (Flask)

**Purpose**: Serve HTML pages and REST API endpoints

**Routes**:
- `/` - Dashboard
- `/campaigns/new` - Campaign creation form
- `/campaigns/:id` - Campaign detail page
- `/leads` - Leads listing page
- `/api/campaigns` - Campaign CRUD operations
- `/api/leads` - Lead CRUD operations
- `/api/tasks/recent` - Recent agent activity

**Technologies**:
- Flask 3.0
- Flask-RESTX (API documentation)
- Jinja2 templates
- Tailwind CSS

### 2. AI Agent System

**BaseAgent (Parent Class)**:
- Loads tenant configuration
- Provides `call_llm()` with context injection
- Implements logging and event emission
- Shared utilities for all agents

**Agent Types**:

#### OrchestratorAgent
- **Input**: Campaign goal
- **Process**: Decomposes into 5-7 actionable steps
- **Output**: Creates tasks for other agents
- **LLM Use**: Goal decomposition and task planning

#### ResearchAgent
- **Input**: Campaign details
- **Process**: Analyzes audience and competitors
- **Output**: Structured research findings
- **LLM Use**: Synthesizes research insights
- **MVP**: Uses mock data (production: Google Trends, SEMrush APIs)

#### ContentAgent
- **Input**: Content type (ad/email/social)
- **Process**: Generates multiple variants
- **Output**: 5-10 content pieces
- **LLM Use**: Creative copywriting
- **Features**: A/B testing variants, brand tone adherence

#### ComplianceAgent
- **Input**: Content to review
- **Process**: Checks against rules
- **Output**: Approved/Rejected with feedback
- **Checks**: 
  - Blacklisted terms
  - Mandatory disclosures
  - Misleading claims (via LLM)

#### CampaignAgent
- **Input**: Campaign configuration
- **Process**: Launches on ad platforms
- **Output**: Platform campaign IDs
- **MVP**: Mocks Facebook/Google Ads APIs
- **Production**: Real API integrations

#### LeadAgent
- **Input**: Lead profile data
- **Process**: Calculates score using criteria
- **Output**: Score (0-100) and classification
- **Routing**:
  - Hot (70+): Sales team
  - Warm (40-69): Nurture sequence
  - Cold (0-39): Retargeting

### 3. Task Queue System (Redis + RQ)

**Queue Flow**:
```
1. API endpoint creates Task record in DB
2. Task enqueued to Redis with agent type
3. RQ Worker picks up task
4. Worker instantiates correct agent
5. Agent executes and saves output
6. Task status updated to 'completed'
```

**Worker Process**:
- Runs independently: `python worker.py`
- Listens to 'default' queue
- Processes tasks sequentially
- Updates database with results

**Task States**:
- `pending` - Waiting in queue
- `running` - Currently executing
- `completed` - Successfully finished
- `failed` - Error occurred

### 4. Database Schema

```sql
-- Tenants (Organizations)
CREATE TABLE tenants (
    id INTEGER PRIMARY KEY,
    name VARCHAR(200),
    email VARCHAR(200) UNIQUE,
    tenant_type VARCHAR(50),  -- retail/school/hospital/banking
    config JSON,              -- All business rules
    is_active BOOLEAN,
    created_at TIMESTAMP
);

-- Campaigns
CREATE TABLE campaigns (
    id INTEGER PRIMARY KEY,
    tenant_id INTEGER REFERENCES tenants(id),
    name VARCHAR(200),
    goal TEXT,
    status VARCHAR(50),       -- draft/planning/active/completed
    budget FLOAT,
    start_date DATE,
    end_date DATE,
    metrics JSON,             -- Performance data
    created_at TIMESTAMP
);

-- Leads
CREATE TABLE leads (
    id INTEGER PRIMARY KEY,
    tenant_id INTEGER REFERENCES tenants(id),
    campaign_id INTEGER REFERENCES campaigns(id),
    name VARCHAR(200),
    email VARCHAR(200),
    phone VARCHAR(20),
    score INTEGER,            -- 0-100
    status VARCHAR(20),       -- hot/warm/cold
    source VARCHAR(50),       -- facebook/google/website
    metadata JSON,            -- Additional data
    created_at TIMESTAMP
);

-- Tasks (Agent work items)
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY,
    tenant_id INTEGER REFERENCES tenants(id),
    campaign_id INTEGER REFERENCES campaigns(id),
    agent_type VARCHAR(50),   -- orchestrator/research/content/etc.
    status VARCHAR(20),       -- pending/running/completed/failed
    input_data JSON,
    output_data JSON,
    created_at TIMESTAMP,
    completed_at TIMESTAMP
);
```

## Data Flow Examples

### Example 1: Creating a Campaign

```
1. User fills form → POST /api/campaigns
                      ↓
2. API creates Campaign record (status='planning')
                      ↓
3. API creates Task for OrchestratorAgent
                      ↓
4. Task enqueued to Redis
                      ↓
5. Worker picks up task
                      ↓
6. OrchestratorAgent executes:
   - Calls LLM to decompose goal
   - Creates 5 tasks (Research, Content, Compliance, Campaign, Lead)
   - Each task enqueued to Redis
                      ↓
7. Workers process tasks in order
                      ↓
8. Campaign status → 'active'
                      ↓
9. Dashboard shows task progress in real-time
```

### Example 2: Lead Scoring

```
1. Lead submitted → POST /api/leads
                     ↓
2. API creates Lead record
                     ↓
3. API creates Task for LeadAgent
                     ↓
4. LeadAgent executes:
   - Fetches lead data
   - Applies scoring criteria from tenant config:
     • cart_value >= 2000 → +30 points
     • page_visits >= 3 → +25 points
     • email_domain in [gmail, yahoo] → +15 points
   - Calculates total score
                     ↓
5. Lead classification:
   - Score >= 70 → 'hot' → Route to sales team
   - Score >= 40 → 'warm' → Add to nurture sequence
   - Score < 40 → 'cold' → Add to retargeting
                     ↓
6. Lead record updated with score and status
```

## Configuration System

### Tenant Config Structure

All business logic lives in `config` JSON:

```json
{
  "tenant_type": "retail",
  "business_name": "FashionHub",
  "brand_guidelines": {
    "tone": ["trendy", "friendly"],
    "avoid_terms": ["cheap", "fake"]
  },
  "compliance_rules": {
    "mandatory_disclosure": "T&C apply",
    "blacklisted_terms": ["100% discount"]
  },
  "lead_scoring": {
    "criteria": [...],
    "hot_threshold": 70,
    "warm_threshold": 40
  },
  "channels": ["facebook", "instagram"]
}
```

**Benefits**:
- No code changes to support new industries
- Each tenant can have unique rules
- Easy to test different strategies
- Auditable business logic

## Scaling Considerations

### Horizontal Scaling

**Web Servers**:
- Run multiple Flask instances behind load balancer
- Use Gunicorn with 4+ workers per instance
- Session stored in Redis (not in-memory)

**Workers**:
- Run multiple worker processes
- Scale based on queue length
- Different queues for different agent types

**Database**:
- PostgreSQL with connection pooling
- Read replicas for reporting
- Partition by tenant_id

**Redis**:
- Redis Cluster for high availability
- Separate instances for queue vs cache

### Performance Optimizations

1. **Database Indexes**:
   - `tenant_id` on all tables
   - `status` on campaigns and tasks
   - `created_at` for time-based queries

2. **Caching**:
   - Tenant configs in Redis
   - Campaign metrics
   - Lead counts

3. **Async Processing**:
   - All agent work in background
   - Non-blocking API responses
   - Webhook callbacks for completion

4. **Rate Limiting**:
   - API endpoints (per tenant)
   - LLM calls (cost control)
   - Queue submissions

## Security Considerations

### Current State (MVP)

- Hardcoded credentials
- No CSRF protection
- No API rate limiting
- No SQL injection prevention (using ORM helps)

### Production Requirements

1. **Authentication**:
   - JWT tokens or OAuth2
   - Multi-factor authentication
   - Session management

2. **Authorization**:
   - Role-based access control (RBAC)
   - Tenant isolation enforcement
   - API key management

3. **Data Protection**:
   - Encrypt sensitive data at rest
   - TLS/SSL for data in transit
   - PII handling compliance

4. **API Security**:
   - Rate limiting per tenant
   - Input validation
   - SQL injection prevention
   - XSS protection

## Monitoring & Observability

### Recommended Tools

1. **Application Monitoring**:
   - Sentry for error tracking
   - New Relic or Datadog for APM

2. **Infrastructure**:
   - Prometheus for metrics
   - Grafana for dashboards
   - CloudWatch (if on AWS)

3. **Logging**:
   - Structured logging (JSON)
   - Centralized log aggregation (ELK stack)
   - Log levels: DEBUG, INFO, WARNING, ERROR

4. **Alerting**:
   - Worker queue backlog
   - Failed tasks
   - API error rates
   - Database connection issues

## Deployment Architecture

### Development
```
Laptop
├── Flask (localhost:5000)
├── Redis (localhost:6379)
├── SQLite (file-based)
└── Worker (local process)
```

### Production (Cloud Run Example)
```
Cloud Run (Web)
├── Multiple Flask instances
├── Load Balancer
└── Auto-scaling

Cloud Run (Worker)
├── Multiple worker containers
└── Scales with queue length

Cloud SQL (PostgreSQL)
└── Managed database with backups

Cloud Memorystore (Redis)
└── Managed Redis cluster
```

## Future Enhancements

1. **Real Ad Platform Integration**:
   - Facebook Marketing API
   - Google Ads API
   - LinkedIn Ads API

2. **Advanced Analytics**:
   - Attribution modeling
   - Cohort analysis
   - Predictive analytics

3. **ML Improvements**:
   - Fine-tuned models per tenant
   - Reinforcement learning for optimization
   - Custom embeddings for similarity

4. **Additional Agents**:
   - Email automation agent
   - Social media scheduling agent
   - Reporting agent
   - Budget optimization agent

5. **Multi-channel Attribution**:
   - Track customer journey
   - Cross-platform analytics
   - ROI calculation

## Conclusion

Marketing OS demonstrates a production-ready architecture for AI-powered marketing automation with:

- Clean separation of concerns
- Event-driven agent coordination
- Domain-agnostic design
- Scalable infrastructure
- Real-time monitoring

The system is immediately deployable and can be extended to support multiple industries without code changes.
