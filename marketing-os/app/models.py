"""
Database models for the Marketing OS.
All models include multi-tenancy support via tenant_id.
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import JSON

db = SQLAlchemy()


class Tenant(db.Model):
    """
    Represents a business/organization using the platform.
    Each tenant has isolated data and custom configuration.
    """
    __tablename__ = 'tenants'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), nullable=False, unique=True)
    tenant_type = db.Column(db.String(50), nullable=False)  # retail/school/hospital/banking
    config = db.Column(JSON, nullable=False)  # Stores all business rules
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    campaigns = db.relationship('Campaign', backref='tenant', lazy=True, cascade='all, delete-orphan')
    leads = db.relationship('Lead', backref='tenant', lazy=True, cascade='all, delete-orphan')
    tasks = db.relationship('Task', backref='tenant', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Tenant {self.name} ({self.tenant_type})>'

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'tenant_type': self.tenant_type,
            'config': self.config,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Campaign(db.Model):
    """
    Marketing campaign created by a tenant.
    Agents work together to plan and execute the campaign.
    """
    __tablename__ = 'campaigns'

    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    goal = db.Column(db.Text, nullable=False)  # Business objective
    status = db.Column(db.String(50), default='draft', nullable=False)  # draft/planning/active/paused/completed
    budget = db.Column(db.Float, nullable=False)
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    metrics = db.Column(JSON, default=dict)  # Performance data
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    leads = db.relationship('Lead', backref='campaign', lazy=True, cascade='all, delete-orphan')
    tasks = db.relationship('Task', backref='campaign', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Campaign {self.name} ({self.status})>'

    def to_dict(self):
        return {
            'id': self.id,
            'tenant_id': self.tenant_id,
            'name': self.name,
            'goal': self.goal,
            'status': self.status,
            'budget': self.budget,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'metrics': self.metrics,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Lead(db.Model):
    """
    Potential customer generated from campaigns.
    Scored and routed by LeadAgent.
    """
    __tablename__ = 'leads'

    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaigns.id'), nullable=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    score = db.Column(db.Integer, default=0, nullable=False)  # 0-100
    status = db.Column(db.String(20), default='cold', nullable=False)  # hot/warm/cold
    source = db.Column(db.String(50), nullable=True)  # facebook/google/website
    metadata = db.Column(JSON, default=dict)  # Additional lead data
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f'<Lead {self.name} ({self.status}, score={self.score})>'

    def to_dict(self):
        return {
            'id': self.id,
            'tenant_id': self.tenant_id,
            'campaign_id': self.campaign_id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'score': self.score,
            'status': self.status,
            'source': self.source,
            'metadata': self.metadata,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Task(db.Model):
    """
    Work item for an AI agent.
    Tracks agent execution and results.
    """
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'), nullable=False)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaigns.id'), nullable=True)
    agent_type = db.Column(db.String(50), nullable=False)  # orchestrator/research/content/compliance/campaign/lead
    status = db.Column(db.String(20), default='pending', nullable=False)  # pending/running/completed/failed
    input_data = db.Column(JSON, nullable=False)
    output_data = db.Column(JSON, default=dict)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)

    def __repr__(self):
        return f'<Task {self.agent_type} ({self.status})>'

    def to_dict(self):
        return {
            'id': self.id,
            'tenant_id': self.tenant_id,
            'campaign_id': self.campaign_id,
            'agent_type': self.agent_type,
            'status': self.status,
            'input_data': self.input_data,
            'output_data': self.output_data,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }
