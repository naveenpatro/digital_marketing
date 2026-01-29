"""
Seed Data - Populate database with sample data for testing.
Run: python seed_data.py
"""
import sys
import os
from datetime import datetime, timedelta

# Add app to path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import create_app
from app.models import db, Tenant, Campaign, Lead, Task

# Create Flask app
app = create_app()


def seed_database():
    """Populate database with sample data."""
    with app.app_context():
        print("Seeding database...")

        # Clear existing data (for development)
        print("Clearing existing data...")
        Task.query.delete()
        Lead.query.delete()
        Campaign.query.delete()
        Tenant.query.delete()
        db.session.commit()

        # Create sample tenant
        print("Creating sample tenant...")
        tenant = Tenant(
            name='FashionHub',
            email='demo@fashionhub.com',
            tenant_type='retail',
            is_active=True,
            config={
                "tenant_type": "retail",
                "business_name": "FashionHub",
                "product_category": "fashion_apparel",
                "brand_guidelines": {
                    "tone": ["trendy", "friendly", "urgent"],
                    "avoid_terms": ["cheap", "fake", "guaranteed", "limited time (if not true)"]
                },
                "compliance_rules": {
                    "mandatory_disclosure": "Terms & conditions apply. Prices inclusive of taxes.",
                    "blacklisted_terms": ["100% discount", "free money", "risk-free"]
                },
                "lead_scoring": {
                    "criteria": [
                        {"field": "cart_value", "threshold": 2000, "score": 30},
                        {"field": "page_visits", "threshold": 3, "score": 25},
                        {"field": "email_domain", "values": ["gmail.com", "yahoo.com"], "score": 15}
                    ],
                    "hot_threshold": 70,
                    "warm_threshold": 40
                },
                "channels": ["facebook", "instagram", "google_search"]
            }
        )
        db.session.add(tenant)
        db.session.commit()
        print(f"Created tenant: {tenant.name} (ID: {tenant.id})")

        # Create sample campaign
        print("Creating sample campaign...")
        campaign = Campaign(
            tenant_id=tenant.id,
            name='Diwali Festival Sale 2024',
            goal='Increase Diwali sales by 50% compared to last year through targeted digital marketing across Facebook, Instagram, and Google. Focus on festive collections with emphasis on traditional wear and gift items.',
            status='active',
            budget=10000.00,
            start_date=datetime.now().date(),
            end_date=(datetime.now() + timedelta(days=30)).date(),
            metrics={
                'impressions': 45230,
                'clicks': 1876,
                'conversions': 142,
                'spend': 3456.78,
                'platform_campaigns': {
                    'facebook': 'fb_camp_123abc',
                    'instagram': 'ig_camp_456def',
                    'google': 'ggl_camp_789ghi'
                }
            }
        )
        db.session.add(campaign)
        db.session.commit()
        print(f"Created campaign: {campaign.name} (ID: {campaign.id})")

        # Create sample tasks
        print("Creating sample tasks...")
        tasks_data = [
            {
                'agent_type': 'orchestrator',
                'status': 'completed',
                'input_data': {'campaign_id': campaign.id, 'goal': campaign.goal},
                'output_data': {
                    'status': 'success',
                    'steps': [
                        {'step': 'Research target audience', 'agent': 'research'},
                        {'step': 'Generate ad content', 'agent': 'content'},
                        {'step': 'Review compliance', 'agent': 'compliance'}
                    ]
                }
            },
            {
                'agent_type': 'research',
                'status': 'completed',
                'input_data': {'campaign_id': campaign.id, 'description': 'Analyze Diwali shopping audience'},
                'output_data': {
                    'status': 'success',
                    'findings': 'Target audience: Urban millennials, age 25-40, interested in traditional fashion...'
                }
            },
            {
                'agent_type': 'content',
                'status': 'completed',
                'input_data': {'campaign_id': campaign.id, 'description': 'Generate Diwali ad copies', 'content_type': 'ad_copy'},
                'output_data': {
                    'status': 'approved',
                    'variants': [
                        {'headline': 'Diwali Sparkle', 'description': 'Celebrate in style', 'cta': 'Shop Now'},
                        {'headline': 'Festival Fashion', 'description': 'Trending ethnic wear', 'cta': 'Explore'}
                    ]
                }
            }
        ]

        for task_data in tasks_data:
            task = Task(
                tenant_id=tenant.id,
                campaign_id=campaign.id,
                agent_type=task_data['agent_type'],
                status=task_data['status'],
                input_data=task_data['input_data'],
                output_data=task_data['output_data'],
                completed_at=datetime.utcnow() if task_data['status'] == 'completed' else None
            )
            db.session.add(task)

        db.session.commit()
        print(f"Created {len(tasks_data)} sample tasks")

        # Create sample leads
        print("Creating sample leads...")
        leads_data = [
            {
                'name': 'Priya Sharma',
                'email': 'priya.sharma@gmail.com',
                'phone': '+91-9876543210',
                'score': 85,
                'status': 'hot',
                'source': 'facebook',
                'metadata': {
                    'cart_value': 3500,
                    'page_visits': 5,
                    'last_activity': '2024-01-28'
                }
            },
            {
                'name': 'Rahul Verma',
                'email': 'rahul.v@yahoo.com',
                'phone': '+91-9123456789',
                'score': 75,
                'status': 'hot',
                'source': 'google',
                'metadata': {
                    'cart_value': 2800,
                    'page_visits': 4,
                    'last_activity': '2024-01-28'
                }
            },
            {
                'name': 'Anita Desai',
                'email': 'anita.desai@gmail.com',
                'phone': '+91-9988776655',
                'score': 55,
                'status': 'warm',
                'source': 'instagram',
                'metadata': {
                    'cart_value': 1500,
                    'page_visits': 3,
                    'last_activity': '2024-01-27'
                }
            },
            {
                'name': 'Vikram Singh',
                'email': 'vikram.singh@gmail.com',
                'phone': '+91-9445566778',
                'score': 45,
                'status': 'warm',
                'source': 'facebook',
                'metadata': {
                    'cart_value': 1200,
                    'page_visits': 2,
                    'last_activity': '2024-01-26'
                }
            },
            {
                'name': 'Sneha Reddy',
                'email': 'sneha.r@outlook.com',
                'phone': '+91-9112233445',
                'score': 25,
                'status': 'cold',
                'source': 'website',
                'metadata': {
                    'cart_value': 500,
                    'page_visits': 1,
                    'last_activity': '2024-01-25'
                }
            }
        ]

        for lead_data in leads_data:
            lead = Lead(
                tenant_id=tenant.id,
                campaign_id=campaign.id,
                name=lead_data['name'],
                email=lead_data['email'],
                phone=lead_data['phone'],
                score=lead_data['score'],
                status=lead_data['status'],
                source=lead_data['source'],
                metadata=lead_data['metadata']
            )
            db.session.add(lead)

        db.session.commit()
        print(f"Created {len(leads_data)} sample leads")

        print("\n✓ Database seeding completed!")
        print("\nYou can now login with:")
        print("  Email: demo@fashionhub.com")
        print("  Password: demo123")
        print("\nRun the app with: python run.py")
        print("Run the worker with: python worker.py")


if __name__ == '__main__':
    seed_database()
