"""
API Routes - RESTful endpoints for the Marketing OS.
"""
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_restx import Api, Resource, fields
from app.models import db, Campaign, Lead, Task, Tenant
from app.services.queue import queue_service

logger = logging.getLogger(__name__)

# Create Blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api')
api = Api(
    api_bp,
    version='1.0',
    title='Marketing OS API',
    description='Autonomous marketing automation platform',
    doc='/docs'
)

# Define namespaces
campaigns_ns = api.namespace('campaigns', description='Campaign operations')
leads_ns = api.namespace('leads', description='Lead operations')
tasks_ns = api.namespace('tasks', description='Task operations')

# API Models for documentation
campaign_model = api.model('Campaign', {
    'name': fields.String(required=True, description='Campaign name'),
    'goal': fields.String(required=True, description='Business objective'),
    'budget': fields.Float(required=True, description='Campaign budget'),
    'start_date': fields.Date(description='Start date'),
    'end_date': fields.Date(description='End date')
})

lead_model = api.model('Lead', {
    'name': fields.String(required=True, description='Lead name'),
    'email': fields.String(required=True, description='Lead email'),
    'phone': fields.String(description='Phone number'),
    'source': fields.String(description='Lead source'),
    'campaign_id': fields.Integer(description='Associated campaign ID'),
    'metadata': fields.Raw(description='Additional lead data')
})


def get_current_tenant_id():
    """
    Get current tenant ID from request context.
    For MVP, defaults to tenant 1.
    In production, this would validate auth token.
    """
    # TODO: Implement proper authentication
    return 1


@campaigns_ns.route('')
class CampaignList(Resource):
    """Campaign collection endpoint."""

    @campaigns_ns.doc('list_campaigns')
    def get(self):
        """Get all campaigns for current tenant."""
        try:
            tenant_id = get_current_tenant_id()

            campaigns = Campaign.query.filter_by(tenant_id=tenant_id).all()

            return {
                'status': 'success',
                'count': len(campaigns),
                'campaigns': [c.to_dict() for c in campaigns]
            }, 200

        except Exception as e:
            logger.error(f"Failed to list campaigns: {str(e)}")
            return {'status': 'error', 'message': str(e)}, 500

    @campaigns_ns.expect(campaign_model)
    @campaigns_ns.doc('create_campaign')
    def post(self):
        """Create a new campaign and queue orchestrator task."""
        try:
            tenant_id = get_current_tenant_id()
            data = request.get_json()

            # Validate required fields
            if not data.get('name') or not data.get('goal'):
                return {'status': 'error', 'message': 'name and goal are required'}, 400

            # Create campaign
            campaign = Campaign(
                tenant_id=tenant_id,
                name=data['name'],
                goal=data['goal'],
                budget=data.get('budget', 0.0),
                start_date=datetime.fromisoformat(data['start_date']) if data.get('start_date') else None,
                end_date=datetime.fromisoformat(data['end_date']) if data.get('end_date') else None,
                status='planning'
            )

            db.session.add(campaign)
            db.session.commit()

            logger.info(f"Created campaign {campaign.id}: {campaign.name}")

            # Get tenant config
            tenant = Tenant.query.get(tenant_id)
            if not tenant:
                return {'status': 'error', 'message': 'Tenant not found'}, 404

            # Queue orchestrator task
            task = Task(
                tenant_id=tenant_id,
                campaign_id=campaign.id,
                agent_type='orchestrator',
                status='pending',
                input_data={
                    'campaign_id': campaign.id,
                    'goal': campaign.goal
                }
            )

            db.session.add(task)
            db.session.commit()

            # Enqueue for processing
            queue_service.enqueue_agent_task(
                agent_type='orchestrator',
                task_id=task.id,
                input_data=task.input_data
            )

            logger.info(f"Queued orchestrator task {task.id} for campaign {campaign.id}")

            return {
                'status': 'success',
                'campaign': campaign.to_dict(),
                'task_id': task.id
            }, 201

        except Exception as e:
            logger.error(f"Failed to create campaign: {str(e)}")
            db.session.rollback()
            return {'status': 'error', 'message': str(e)}, 500


@campaigns_ns.route('/<int:campaign_id>')
class CampaignDetail(Resource):
    """Individual campaign endpoint."""

    @campaigns_ns.doc('get_campaign')
    def get(self, campaign_id):
        """Get campaign details with tasks."""
        try:
            tenant_id = get_current_tenant_id()

            campaign = Campaign.query.filter_by(
                id=campaign_id,
                tenant_id=tenant_id
            ).first()

            if not campaign:
                return {'status': 'error', 'message': 'Campaign not found'}, 404

            # Get associated tasks
            tasks = Task.query.filter_by(campaign_id=campaign_id).all()

            # Get associated leads
            leads = Lead.query.filter_by(campaign_id=campaign_id).all()

            return {
                'status': 'success',
                'campaign': campaign.to_dict(),
                'tasks': [t.to_dict() for t in tasks],
                'leads': [l.to_dict() for l in leads],
                'stats': {
                    'total_tasks': len(tasks),
                    'completed_tasks': sum(1 for t in tasks if t.status == 'completed'),
                    'total_leads': len(leads),
                    'hot_leads': sum(1 for l in leads if l.status == 'hot')
                }
            }, 200

        except Exception as e:
            logger.error(f"Failed to get campaign: {str(e)}")
            return {'status': 'error', 'message': str(e)}, 500


@leads_ns.route('')
class LeadList(Resource):
    """Lead collection endpoint."""

    @leads_ns.doc('list_leads')
    @leads_ns.param('status', 'Filter by status (hot/warm/cold)')
    @leads_ns.param('campaign_id', 'Filter by campaign ID')
    def get(self):
        """Get all leads for current tenant with optional filters."""
        try:
            tenant_id = get_current_tenant_id()

            # Build query
            query = Lead.query.filter_by(tenant_id=tenant_id)

            # Apply filters
            status = request.args.get('status')
            if status:
                query = query.filter_by(status=status)

            campaign_id = request.args.get('campaign_id')
            if campaign_id:
                query = query.filter_by(campaign_id=int(campaign_id))

            leads = query.all()

            return {
                'status': 'success',
                'count': len(leads),
                'leads': [l.to_dict() for l in leads]
            }, 200

        except Exception as e:
            logger.error(f"Failed to list leads: {str(e)}")
            return {'status': 'error', 'message': str(e)}, 500

    @leads_ns.expect(lead_model)
    @leads_ns.doc('create_lead')
    def post(self):
        """Create a new lead and queue scoring task."""
        try:
            tenant_id = get_current_tenant_id()
            data = request.get_json()

            # Validate required fields
            if not data.get('name') or not data.get('email'):
                return {'status': 'error', 'message': 'name and email are required'}, 400

            # Create lead
            lead = Lead(
                tenant_id=tenant_id,
                campaign_id=data.get('campaign_id'),
                name=data['name'],
                email=data['email'],
                phone=data.get('phone'),
                source=data.get('source', 'website'),
                metadata=data.get('metadata', {})
            )

            db.session.add(lead)
            db.session.commit()

            logger.info(f"Created lead {lead.id}: {lead.name}")

            # Queue lead scoring task
            task = Task(
                tenant_id=tenant_id,
                campaign_id=lead.campaign_id,
                agent_type='lead',
                status='pending',
                input_data={
                    'lead_id': lead.id
                }
            )

            db.session.add(task)
            db.session.commit()

            # Enqueue for processing
            queue_service.enqueue_agent_task(
                agent_type='lead',
                task_id=task.id,
                input_data=task.input_data
            )

            logger.info(f"Queued lead scoring task {task.id} for lead {lead.id}")

            return {
                'status': 'success',
                'lead': lead.to_dict(),
                'task_id': task.id
            }, 201

        except Exception as e:
            logger.error(f"Failed to create lead: {str(e)}")
            db.session.rollback()
            return {'status': 'error', 'message': str(e)}, 500


@tasks_ns.route('/recent')
class RecentTasks(Resource):
    """Recent tasks endpoint for dashboard."""

    @tasks_ns.doc('get_recent_tasks')
    @tasks_ns.param('limit', 'Number of tasks to return (default 20)')
    def get(self):
        """Get recent tasks for current tenant."""
        try:
            tenant_id = get_current_tenant_id()
            limit = request.args.get('limit', 20, type=int)

            tasks = Task.query.filter_by(tenant_id=tenant_id)\
                .order_by(Task.created_at.desc())\
                .limit(limit)\
                .all()

            return {
                'status': 'success',
                'count': len(tasks),
                'tasks': [t.to_dict() for t in tasks]
            }, 200

        except Exception as e:
            logger.error(f"Failed to get recent tasks: {str(e)}")
            return {'status': 'error', 'message': str(e)}, 500
