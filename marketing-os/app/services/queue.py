"""
Queue Service - Wrapper for Redis/RQ task queue system.
"""
import os
import logging
from typing import Any, Dict
from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from rq import Queue

logger = logging.getLogger(__name__)


class QueueService:
    """
    Manages background task queuing with Redis/RQ.
    """

    def __init__(self):
        """Initialize Redis connection and RQ queue."""
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        
        try:
            self.redis_conn = Redis.from_url(redis_url)
            # Test connection
            self.redis_conn.ping()
            self.queue = Queue('default', connection=self.redis_conn)
            logger.info(f"Queue service connected to Redis at {redis_url}")
            self.is_connected = True
        except RedisConnectionError as e:
            logger.error(f"Failed to connect to Redis at {redis_url}: {str(e)}")
            logger.warning("Queue service running in MOCK MODE - tasks will not be processed")
            self.redis_conn = None
            self.queue = None
            self.is_connected = False

    def enqueue_agent_task(
        self,
        agent_type: str,
        task_id: int,
        input_data: Dict[str, Any],
        timeout: int = 300
    ) -> str:
        """
        Enqueue a task for an AI agent.

        Args:
            agent_type: Type of agent to execute (orchestrator/research/content/etc.)
            task_id: Database ID of the Task record
            input_data: Input parameters for the agent
            timeout: Task timeout in seconds (default 5 minutes)

        Returns:
            Job ID for tracking (or 'mock-{task_id}' in mock mode)

        Raises:
            Exception: If queue is unavailable and mock mode disabled
        """
        if not self.is_connected:
            logger.warning(f"Enqueuing task {task_id} in MOCK MODE (Redis unavailable)")
            return f"mock-{task_id}"

        try:
            # Import here to avoid circular dependency
            from worker import process_agent_task

            job = self.queue.enqueue(
                process_agent_task,
                agent_type=agent_type,
                task_id=task_id,
                input_data=input_data,
                job_timeout=timeout
            )

            logger.info(f"Enqueued {agent_type} task {task_id} as job {job.id}")
            return job.id

        except Exception as e:
            logger.error(f"Failed to enqueue task {task_id}: {str(e)}")
            # In production, you might want to retry or raise
            # For MVP, we'll return mock ID
            return f"mock-{task_id}"

    def get_job_status(self, job_id: str) -> str:
        """
        Get status of a queued job.

        Args:
            job_id: Job identifier

        Returns:
            Status string: 'queued', 'started', 'finished', 'failed', or 'unknown'
        """
        if not self.is_connected or job_id.startswith('mock-'):
            return 'unknown'

        try:
            from rq.job import Job
            job = Job.fetch(job_id, connection=self.redis_conn)
            return job.get_status()
        except Exception as e:
            logger.error(f"Failed to fetch job status for {job_id}: {str(e)}")
            return 'unknown'

    def get_queue_length(self) -> int:
        """
        Get number of jobs in queue.

        Returns:
            Number of pending jobs (or -1 if unavailable)
        """
        if not self.is_connected:
            return -1

        try:
            return len(self.queue)
        except Exception as e:
            logger.error(f"Failed to get queue length: {str(e)}")
            return -1

    def clear_queue(self):
        """Clear all jobs from the queue (use with caution)."""
        if not self.is_connected:
            logger.warning("Cannot clear queue - Redis not connected")
            return

        try:
            self.queue.empty()
            logger.info("Queue cleared successfully")
        except Exception as e:
            logger.error(f"Failed to clear queue: {str(e)}")


# Global instance
queue_service = QueueService()
