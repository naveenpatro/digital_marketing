"""
Web Routes - HTML page endpoints for the dashboard.
"""
import logging
from flask import Blueprint, render_template, redirect, url_for, request, session
from app.models import Campaign, Lead, Task, Tenant

logger = logging.getLogger(__name__)

web_bp = Blueprint('web', __name__)


def get_current_tenant_id():
    """
    Get current tenant ID from session.
    For MVP, defaults to tenant 1.
    """
    return session.get('tenant_id', 1)


def is_logged_in():
    """Check if user is logged in."""
    return 'tenant_id' in session


@web_bp.route('/')
def index():
    """Root route - redirect to dashboard or login."""
    if is_logged_in():
        return redirect(url_for('web.dashboard'))
    return redirect(url_for('web.login'))


@web_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page with hardcoded credentials for MVP."""
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        # Hardcoded credentials for MVP
        # In production, implement proper authentication
        if email == 'demo@fashionhub.com' and password == 'demo123':
            session['tenant_id'] = 1
            logger.info(f"User logged in: {email}")
            return redirect(url_for('web.dashboard'))
        else:
            return render_template('login.html', error='Invalid credentials')

    return render_template('login.html')


@web_bp.route('/logout')
def logout():
    """Logout and clear session."""
    session.clear()
    return redirect(url_for('web.login'))


@web_bp.route('/dashboard')
def dashboard():
    """Main dashboard with metrics overview."""
    if not is_logged_in():
        return redirect(url_for('web.login'))

    try:
        tenant_id = get_current_tenant_id()

        # Get tenant info
        tenant = Tenant.query.get(tenant_id)

        # Calculate metrics
        total_campaigns = Campaign.query.filter_by(tenant_id=tenant_id).count()
        active_campaigns = Campaign.query.filter_by(
            tenant_id=tenant_id,
            status='active'
        ).count()

        total_leads = Lead.query.filter_by(tenant_id=tenant_id).count()
        hot_leads = Lead.query.filter_by(
            tenant_id=tenant_id,
            status='hot'
        ).count()

        # Get recent campaigns
        recent_campaigns = Campaign.query.filter_by(tenant_id=tenant_id)\
            .order_by(Campaign.created_at.desc())\
            .limit(10)\
            .all()

        return render_template(
            'dashboard.html',
            tenant=tenant,
            metrics={
                'total_campaigns': total_campaigns,
                'active_campaigns': active_campaigns,
                'total_leads': total_leads,
                'hot_leads': hot_leads
            },
            recent_campaigns=recent_campaigns
        )

    except Exception as e:
        logger.error(f"Dashboard error: {str(e)}")
        return f"Error loading dashboard: {str(e)}", 500


@web_bp.route('/campaigns/new', methods=['GET'])
def campaign_new():
    """Campaign creation form."""
    if not is_logged_in():
        return redirect(url_for('web.login'))

    tenant_id = get_current_tenant_id()
    tenant = Tenant.query.get(tenant_id)

    return render_template('campaign_create.html', tenant=tenant)


@web_bp.route('/campaigns/<int:campaign_id>')
def campaign_detail(campaign_id):
    """Campaign detail page with task progress."""
    if not is_logged_in():
        return redirect(url_for('web.login'))

    try:
        tenant_id = get_current_tenant_id()

        # Get campaign
        campaign = Campaign.query.filter_by(
            id=campaign_id,
            tenant_id=tenant_id
        ).first()

        if not campaign:
            return "Campaign not found", 404

        # Get tasks for this campaign
        tasks = Task.query.filter_by(campaign_id=campaign_id)\
            .order_by(Task.created_at.asc())\
            .all()

        # Get leads for this campaign
        leads = Lead.query.filter_by(campaign_id=campaign_id)\
            .order_by(Lead.created_at.desc())\
            .limit(50)\
            .all()

        # Calculate task completion
        total_tasks = len(tasks)
        completed_tasks = sum(1 for t in tasks if t.status == 'completed')
        progress_percent = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0

        # Get or generate mock performance metrics
        metrics = campaign.metrics or {}
        if 'impressions' not in metrics:
            # Generate mock metrics for display
            import random
            metrics = {
                'impressions': random.randint(10000, 50000),
                'clicks': random.randint(500, 2000),
                'conversions': random.randint(50, 200),
                'spend': round(campaign.budget * random.uniform(0.3, 0.7), 2)
            }

        return render_template(
            'campaign_detail.html',
            campaign=campaign,
            tasks=tasks,
            leads=leads,
            metrics=metrics,
            progress_percent=progress_percent,
            total_tasks=total_tasks,
            completed_tasks=completed_tasks
        )

    except Exception as e:
        logger.error(f"Campaign detail error: {str(e)}")
        return f"Error loading campaign: {str(e)}", 500


@web_bp.route('/leads')
def leads():
    """Leads listing page with filters."""
    if not is_logged_in():
        return redirect(url_for('web.login'))

    try:
        tenant_id = get_current_tenant_id()

        # Get filter parameters
        status_filter = request.args.get('status')
        campaign_filter = request.args.get('campaign_id', type=int)

        # Build query
        query = Lead.query.filter_by(tenant_id=tenant_id)

        if status_filter:
            query = query.filter_by(status=status_filter)

        if campaign_filter:
            query = query.filter_by(campaign_id=campaign_filter)

        # Get leads
        all_leads = query.order_by(Lead.created_at.desc()).all()

        # Get campaigns for filter dropdown
        campaigns = Campaign.query.filter_by(tenant_id=tenant_id).all()

        return render_template(
            'leads.html',
            leads=all_leads,
            campaigns=campaigns,
            current_status=status_filter,
            current_campaign=campaign_filter
        )

    except Exception as e:
        logger.error(f"Leads page error: {str(e)}")
        return f"Error loading leads: {str(e)}", 500
