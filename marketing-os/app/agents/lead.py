"""
Lead Agent - Scores and routes leads based on engagement and profile data.
"""
import logging
from typing import Dict, Any
from app.agents.base import BaseAgent

logger = logging.getLogger(__name__)


class LeadAgent(BaseAgent):
    """
    Scores leads and routes them to appropriate channels.
    """

    def _get_default_system_prompt(self) -> str:
        """Override to provide lead-specific instructions."""
        return """You are a lead scoring agent for marketing automation.

Your job is to evaluate lead quality based on engagement signals and profile data.

Consider factors like:
- Engagement level (page visits, time on site, email opens)
- Transaction value (cart value, purchase history)
- Demographics and firmographics
- Behavioral signals

Classify leads as hot/warm/cold and recommend appropriate follow-up actions."""

    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Score and route a lead.

        Args:
            input_data: Must contain 'lead_id'

        Returns:
            Dictionary with score, status, and routing decision
        """
        try:
            # Validate input
            self.validate_input(input_data, ['lead_id'])

            lead_id = input_data['lead_id']

            logger.info(f"Lead agent scoring lead {lead_id}")

            # Get lead data
            lead_data = self._get_lead_data(lead_id)

            if not lead_data:
                raise ValueError(f"Lead {lead_id} not found")

            # Calculate score
            score = self._calculate_score(lead_data)

            # Classify status
            status = self._classify_status(score)

            # Determine routing
            routing = self._determine_routing(score, status, lead_data)

            # Update lead in database
            self._update_lead(lead_id, score, status)

            # Log decision
            self.log_decision(
                action='lead_scored',
                details={
                    'lead_id': lead_id,
                    'score': score,
                    'status': status,
                    'routing': routing
                }
            )

            return {
                'status': 'success',
                'lead_id': lead_id,
                'score': score,
                'classification': status,
                'routing': routing,
                'next_action': self._get_next_action(status)
            }

        except Exception as e:
            logger.error(f"Lead agent execution failed: {str(e)}")
            return {
                'status': 'failed',
                'error': str(e)
            }

    def _calculate_score(self, lead_data: Dict[str, Any]) -> int:
        """
        Calculate lead score based on configured criteria.

        Args:
            lead_data: Lead information

        Returns:
            Score (0-100)
        """
        scoring_criteria = self.get_config_value('lead_scoring.criteria', [])
        
        total_score = 0

        for criterion in scoring_criteria:
            field = criterion.get('field')
            threshold = criterion.get('threshold')
            score_value = criterion.get('score', 0)
            values = criterion.get('values', [])

            # Get lead metadata
            metadata = lead_data.get('metadata', {})

            # Check threshold-based criteria
            if threshold is not None and field in metadata:
                try:
                    field_value = float(metadata[field])
                    if field_value >= threshold:
                        total_score += score_value
                        logger.debug(f"Lead scored {score_value} points for {field} >= {threshold}")
                except (ValueError, TypeError):
                    pass

            # Check value-based criteria (e.g., email domain)
            if values and field in lead_data:
                field_value = lead_data[field]
                if field_value in values:
                    total_score += score_value
                    logger.debug(f"Lead scored {score_value} points for {field} in {values}")

        # Ensure score is within 0-100 range
        total_score = max(0, min(100, total_score))

        logger.info(f"Lead calculated score: {total_score}")

        return total_score

    def _classify_status(self, score: int) -> str:
        """
        Classify lead as hot/warm/cold based on score.

        Args:
            score: Lead score (0-100)

        Returns:
            Status string
        """
        hot_threshold = self.get_config_value('lead_scoring.hot_threshold', 70)
        warm_threshold = self.get_config_value('lead_scoring.warm_threshold', 40)

        if score >= hot_threshold:
            return 'hot'
        elif score >= warm_threshold:
            return 'warm'
        else:
            return 'cold'

    def _determine_routing(self, score: int, status: str, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Determine how to route the lead.

        Args:
            score: Lead score
            status: hot/warm/cold
            lead_data: Lead information

        Returns:
            Routing decision
        """
        routing = {
            'channel': None,
            'action': None,
            'priority': None
        }

        if status == 'hot':
            routing['channel'] = 'sales_team'
            routing['action'] = 'immediate_contact'
            routing['priority'] = 'high'
            # In production, would integrate with CRM
            logger.info(f"Hot lead {lead_data['id']} routed to sales team")

        elif status == 'warm':
            routing['channel'] = 'email_nurture'
            routing['action'] = 'nurture_sequence'
            routing['priority'] = 'medium'
            # In production, would trigger email automation
            logger.info(f"Warm lead {lead_data['id']} added to nurture campaign")

        else:  # cold
            routing['channel'] = 'retargeting'
            routing['action'] = 'ad_retargeting'
            routing['priority'] = 'low'
            logger.info(f"Cold lead {lead_data['id']} added to retargeting audience")

        return routing

    def _get_next_action(self, status: str) -> str:
        """
        Get recommended next action for the lead.

        Args:
            status: Lead status

        Returns:
            Action description
        """
        actions = {
            'hot': 'Contact within 24 hours. High purchase intent.',
            'warm': 'Enroll in nurture sequence. Continue engagement.',
            'cold': 'Add to retargeting audience. Build awareness.'
        }

        return actions.get(status, 'Monitor activity')

    def _get_lead_data(self, lead_id: int) -> Dict[str, Any]:
        """
        Get lead data from database.

        Args:
            lead_id: Lead ID

        Returns:
            Lead data dictionary
        """
        from app.models import Lead

        try:
            lead = Lead.query.get(lead_id)
            if lead:
                return {
                    'id': lead.id,
                    'name': lead.name,
                    'email': lead.email,
                    'phone': lead.phone,
                    'source': lead.source,
                    'metadata': lead.metadata or {}
                }
            return None
        except Exception as e:
            logger.error(f"Failed to fetch lead data: {e}")
            return None

    def _update_lead(self, lead_id: int, score: int, status: str):
        """
        Update lead score and status in database.

        Args:
            lead_id: Lead ID
            score: Calculated score
            status: Classified status
        """
        from app.models import db, Lead

        try:
            lead = Lead.query.get(lead_id)
            if lead:
                lead.score = score
                lead.status = status
                db.session.commit()
                logger.info(f"Updated lead {lead_id}: score={score}, status={status}")
        except Exception as e:
            logger.error(f"Failed to update lead: {e}")
            db.session.rollback()
