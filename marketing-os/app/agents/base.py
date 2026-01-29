"""
Base Agent - Parent class for all AI agents.
Provides common functionality like LLM access, logging, and event emission.
"""
import logging
import json
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all AI agents.
    Handles tenant context, LLM calls, and task coordination.
    """

    def __init__(self, tenant_id: int, tenant_config: Dict[str, Any]):
        """
        Initialize agent with tenant context.

        Args:
            tenant_id: Database ID of the tenant
            tenant_config: Tenant's configuration JSON (business rules, brand guidelines, etc.)
        """
        self.tenant_id = tenant_id
        self.tenant_config = tenant_config
        self.agent_type = self.__class__.__name__.replace('Agent', '').lower()
        
        logger.info(f"Initialized {self.agent_type} agent for tenant {tenant_id}")

    @abstractmethod
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the agent's core logic.
        Must be implemented by child classes.

        Args:
            input_data: Task-specific input parameters

        Returns:
            Task output data
        """
        pass

    def call_llm(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        Call LLM with automatic tenant context injection.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt override
            temperature: Sampling temperature
            max_tokens: Maximum response tokens

        Returns:
            LLM response text
        """
        from app.services.llm import llm_service

        # Build system prompt with agent-specific context
        if not system_prompt:
            system_prompt = self._get_default_system_prompt()

        # Call LLM with tenant context
        response = llm_service.generate(
            prompt=prompt,
            tenant_context=self.tenant_config,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens
        )

        # Log the interaction
        self.log_decision(
            action='llm_call',
            details={
                'prompt_preview': prompt[:200],
                'response_preview': response[:200],
                'temperature': temperature
            }
        )

        return response

    def _get_default_system_prompt(self) -> str:
        """
        Get default system prompt for this agent type.
        Can be overridden by child classes.

        Returns:
            System prompt string
        """
        return f"You are a {self.agent_type} agent for marketing automation."

    def log_decision(self, action: str, details: Dict[str, Any]):
        """
        Log agent decision for audit trail.

        Args:
            action: Type of action taken
            details: Action details
        """
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'agent_type': self.agent_type,
            'tenant_id': self.tenant_id,
            'action': action,
            'details': details
        }
        
        logger.info(f"Agent Decision: {json.dumps(log_entry)}")

    def emit_event(
        self,
        event_type: str,
        agent_type: str,
        campaign_id: Optional[int],
        input_data: Dict[str, Any]
    ) -> int:
        """
        Emit event to queue task for another agent.

        Args:
            event_type: Type of event (e.g., 'task_created')
            agent_type: Target agent type
            campaign_id: Associated campaign ID
            input_data: Input data for the target agent

        Returns:
            Created task ID
        """
        from app.models import db, Task
        from app.services.queue import queue_service

        # Create task record
        task = Task(
            tenant_id=self.tenant_id,
            campaign_id=campaign_id,
            agent_type=agent_type,
            status='pending',
            input_data=input_data
        )
        db.session.add(task)
        db.session.commit()

        self.log_decision(
            action='emit_event',
            details={
                'event_type': event_type,
                'target_agent': agent_type,
                'task_id': task.id,
                'campaign_id': campaign_id
            }
        )

        # Queue the task
        queue_service.enqueue_agent_task(
            agent_type=agent_type,
            task_id=task.id,
            input_data=input_data
        )

        return task.id

    def get_config_value(self, key_path: str, default: Any = None) -> Any:
        """
        Safely get value from tenant config using dot notation.

        Args:
            key_path: Path to config value (e.g., 'brand_guidelines.tone')
            default: Default value if key not found

        Returns:
            Config value or default

        Example:
            tone = self.get_config_value('brand_guidelines.tone', ['professional'])
        """
        keys = key_path.split('.')
        value = self.tenant_config

        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default

    def validate_input(self, input_data: Dict[str, Any], required_keys: list) -> bool:
        """
        Validate that input data contains required keys.

        Args:
            input_data: Input dictionary
            required_keys: List of required key names

        Returns:
            True if valid, False otherwise

        Raises:
            ValueError: If validation fails
        """
        missing_keys = [key for key in required_keys if key not in input_data]
        
        if missing_keys:
            error_msg = f"Missing required input keys: {', '.join(missing_keys)}"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        return True
