"""
Orchestrator Agent - Decomposes high-level goals into actionable steps and coordinates agents.
"""
import json
import logging
from typing import Dict, Any
from app.agents.base import BaseAgent

logger = logging.getLogger(__name__)


class OrchestratorAgent(BaseAgent):
    """
    Breaks down business goals into agent tasks and manages execution flow.
    """

    def _get_default_system_prompt(self) -> str:
        """Override to provide orchestrator-specific instructions."""
        return """You are an orchestrator agent for marketing automation.

Your job is to break down high-level business goals into specific, actionable steps.

For each step, determine which agent should handle it:
- research: Audience analysis, competitor research, keyword opportunities
- content: Ad copy, email text, social media posts
- compliance: Content review against brand guidelines and regulations
- campaign: Launch campaigns on ad platforms (Facebook, Google, etc.)
- lead: Score leads and route to appropriate channels

Return your response as a JSON array of steps with this structure:
{
    "steps": [
        {"step": "Description of what to do", "agent": "agent_type", "priority": 1},
        ...
    ]
}

Be specific and actionable. Each step should be something a single agent can complete.
"""

    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Decompose campaign goal into agent tasks.

        Args:
            input_data: Must contain 'goal' and 'campaign_id'

        Returns:
            Dictionary with 'steps' and 'task_ids'
        """
        try:
            # Validate input
            self.validate_input(input_data, ['goal', 'campaign_id'])

            goal = input_data['goal']
            campaign_id = input_data['campaign_id']

            logger.info(f"Orchestrator decomposing goal for campaign {campaign_id}: {goal}")

            # Update campaign status to 'planning'
            self._update_campaign_status(campaign_id, 'planning')

            # Use LLM to decompose goal
            prompt = f"""
Business Goal: {goal}

Business Context:
- Type: {self.tenant_config.get('tenant_type', 'general')}
- Name: {self.tenant_config.get('business_name', 'Business')}
- Channels: {', '.join(self.tenant_config.get('channels', ['digital']))}

Break this goal down into 5-7 specific, actionable steps.
Assign each step to the appropriate agent (research/content/compliance/campaign/lead).
Order steps by priority (1 = highest).
"""

            response = self.call_llm(prompt, temperature=0.5)

            # Parse LLM response
            steps = self._parse_steps(response)

            if not steps:
                raise ValueError("Failed to parse steps from LLM response")

            logger.info(f"Decomposed goal into {len(steps)} steps")

            # Create tasks for each step
            task_ids = []
            for i, step in enumerate(steps):
                task_id = self._create_agent_task(
                    agent_type=step['agent'],
                    campaign_id=campaign_id,
                    step_description=step['step'],
                    priority=step.get('priority', i + 1),
                    dependencies=step.get('dependencies', [])
                )
                task_ids.append(task_id)
                logger.info(f"Created task {task_id} for {step['agent']}: {step['step']}")

            # Update campaign status to 'active'
            self._update_campaign_status(campaign_id, 'active')

            return {
                'status': 'success',
                'steps': steps,
                'task_ids': task_ids,
                'message': f'Goal decomposed into {len(steps)} tasks'
            }

        except Exception as e:
            logger.error(f"Orchestrator execution failed: {str(e)}")
            return {
                'status': 'failed',
                'error': str(e)
            }

    def _parse_steps(self, llm_response: str) -> list:
        """
        Parse steps from LLM JSON response.

        Args:
            llm_response: Raw LLM output

        Returns:
            List of step dictionaries
        """
        try:
            # Try to extract JSON from response
            if '```json' in llm_response:
                # Extract JSON from markdown code block
                json_str = llm_response.split('```json')[1].split('```')[0].strip()
            elif '{' in llm_response:
                # Extract JSON object
                start = llm_response.find('{')
                end = llm_response.rfind('}') + 1
                json_str = llm_response[start:end]
            else:
                json_str = llm_response

            data = json.loads(json_str)
            
            if 'steps' in data:
                return data['steps']
            elif isinstance(data, list):
                return data
            else:
                raise ValueError("No 'steps' key in response")

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse LLM JSON: {e}. Using fallback steps.")
            return self._get_fallback_steps()

    def _get_fallback_steps(self) -> list:
        """
        Return default steps when LLM parsing fails.

        Returns:
            Default step list
        """
        return [
            {"step": "Research target audience and competitors", "agent": "research", "priority": 1},
            {"step": "Generate ad copy variants", "agent": "content", "priority": 2},
            {"step": "Review content for compliance", "agent": "compliance", "priority": 3},
            {"step": "Launch marketing campaign", "agent": "campaign", "priority": 4},
            {"step": "Score and route incoming leads", "agent": "lead", "priority": 5}
        ]

    def _create_agent_task(
        self,
        agent_type: str,
        campaign_id: int,
        step_description: str,
        priority: int = 1,
        dependencies: list = None
    ) -> int:
        """
        Create a task for a specific agent.

        Args:
            agent_type: Type of agent
            campaign_id: Campaign ID
            step_description: What the agent should do
            priority: Execution priority
            dependencies: List of task IDs this depends on

        Returns:
            Created task ID
        """
        input_data = {
            'campaign_id': campaign_id,
            'description': step_description,
            'priority': priority,
            'dependencies': dependencies or []
        }

        # Emit event to create task
        task_id = self.emit_event(
            event_type='task_created',
            agent_type=agent_type,
            campaign_id=campaign_id,
            input_data=input_data
        )

        return task_id

    def _update_campaign_status(self, campaign_id: int, status: str):
        """
        Update campaign status in database.

        Args:
            campaign_id: Campaign ID
            status: New status
        """
        from app.models import db, Campaign

        try:
            campaign = Campaign.query.get(campaign_id)
            if campaign:
                campaign.status = status
                db.session.commit()
                logger.info(f"Updated campaign {campaign_id} status to {status}")
        except Exception as e:
            logger.error(f"Failed to update campaign status: {e}")
            db.session.rollback()
