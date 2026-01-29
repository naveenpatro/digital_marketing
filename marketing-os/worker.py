"""
Worker Process - Executes agent tasks from the Redis queue.
Run this in a separate process: python worker.py
"""
import os
import sys
import logging
from redis import Redis
from rq import Worker, Queue, Connection
from datetime import datetime

# Add app to path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import create_app
from app.models import db, Task, Tenant
from app.agents.orchestrator import OrchestratorAgent
from app.agents.research import ResearchAgent
from app.agents.content import ContentAgent
from app.agents.compliance import ComplianceAgent
from app.agents.campaign import CampaignAgent
from app.agents.lead import LeadAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Create Flask app context
app = create_app()

# Agent type mapping
AGENT_CLASSES = {
    'orchestrator': OrchestratorAgent,
    'research': ResearchAgent,
    'content': ContentAgent,
    'compliance': ComplianceAgent,
    'campaign': CampaignAgent,
    'lead': LeadAgent
}


def process_agent_task(agent_type: str, task_id: int, input_data: dict):
    """
    Process a single agent task.
    This function is called by RQ workers.

    Args:
        agent_type: Type of agent to instantiate
        task_id: Database ID of the task
        input_data: Input parameters for the agent

    Returns:
        Task output data
    """
    with app.app_context():
        try:
            logger.info(f"Processing task {task_id} with {agent_type} agent")

            # Get task from database
            task = Task.query.get(task_id)
            if not task:
                raise ValueError(f"Task {task_id} not found")

            # Update task status
            task.status = 'running'
            db.session.commit()

            # Get tenant configuration
            tenant = Tenant.query.get(task.tenant_id)
            if not tenant:
                raise ValueError(f"Tenant {task.tenant_id} not found")

            # Get agent class
            agent_class = AGENT_CLASSES.get(agent_type)
            if not agent_class:
                raise ValueError(f"Unknown agent type: {agent_type}")

            # Instantiate agent
            agent = agent_class(
                tenant_id=tenant.id,
                tenant_config=tenant.config
            )

            # Execute agent
            logger.info(f"Executing {agent_type} agent for task {task_id}")
            output_data = agent.execute(input_data)

            # Update task with results
            task.output_data = output_data
            task.status = 'completed' if output_data.get('status') != 'failed' else 'failed'
            task.completed_at = datetime.utcnow()

            db.session.commit()

            logger.info(f"Task {task_id} completed with status: {task.status}")

            return output_data

        except Exception as e:
            logger.error(f"Task {task_id} failed: {str(e)}", exc_info=True)

            # Update task status
            if task:
                task.status = 'failed'
                task.output_data = {
                    'status': 'failed',
                    'error': str(e)
                }
                task.completed_at = datetime.utcnow()
                db.session.commit()

            raise


def run_worker():
    """
    Start the RQ worker.
    """
    redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')

    try:
        redis_conn = Redis.from_url(redis_url)
        redis_conn.ping()
        logger.info(f"Connected to Redis at {redis_url}")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        logger.error("Make sure Redis is running: redis-server")
        sys.exit(1)

    # Create queue
    with Connection(redis_conn):
        worker = Worker(['default'])
        logger.info("Worker started. Listening for tasks...")
        logger.info("Press Ctrl+C to stop")
        worker.work()


if __name__ == '__main__':
    run_worker()
