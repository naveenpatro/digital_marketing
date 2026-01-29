"""
Research Agent - Analyzes target audiences, competitors, and market opportunities.
"""
import logging
from typing import Dict, Any
from app.agents.base import BaseAgent

logger = logging.getLogger(__name__)


class ResearchAgent(BaseAgent):
    """
    Conducts market research to inform campaign strategy.
    """

    def _get_default_system_prompt(self) -> str:
        """Override to provide research-specific instructions."""
        return """You are a market research agent for marketing automation.

Your job is to analyze target audiences, identify competitor strategies, and find market opportunities.

Provide insights on:
- Demographics and psychographics
- Customer pain points and motivations
- Competitor positioning and messaging
- Recommended channels and tactics
- Keyword opportunities

Be specific and data-driven. Focus on actionable insights."""

    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Conduct audience and competitor research.

        Args:
            input_data: Must contain 'campaign_id' and 'description'

        Returns:
            Dictionary with research findings
        """
        try:
            # Validate input
            self.validate_input(input_data, ['campaign_id', 'description'])

            campaign_id = input_data['campaign_id']
            description = input_data['description']

            logger.info(f"Research agent analyzing for campaign {campaign_id}")

            # Get campaign details
            campaign_goal = self._get_campaign_goal(campaign_id)

            # For MVP, we simulate web research with realistic mock data
            # In production, this would integrate with real APIs (Google Trends, SEMrush, etc.)
            research_findings = self._conduct_research(campaign_goal, description)

            # Log findings
            self.log_decision(
                action='research_completed',
                details={
                    'campaign_id': campaign_id,
                    'findings_preview': research_findings[:200]
                }
            )

            return {
                'status': 'success',
                'findings': research_findings,
                'audience_profile': self._extract_audience_profile(research_findings),
                'recommended_channels': self._extract_channels(research_findings),
                'keywords': self._extract_keywords(research_findings)
            }

        except Exception as e:
            logger.error(f"Research agent execution failed: {str(e)}")
            return {
                'status': 'failed',
                'error': str(e)
            }

    def _conduct_research(self, goal: str, description: str) -> str:
        """
        Conduct research using LLM with simulated data.

        Args:
            goal: Campaign goal
            description: Research focus

        Returns:
            Research findings text
        """
        business_name = self.get_config_value('business_name', 'Business')
        product_category = self.get_config_value('product_category', 'general')
        channels = self.get_config_value('channels', ['digital'])

        prompt = f"""
Conduct comprehensive market research for this campaign:

Campaign Goal: {goal}
Focus: {description}

Business Context:
- Name: {business_name}
- Category: {product_category}
- Available Channels: {', '.join(channels)}

Provide a detailed research report covering:

1. TARGET AUDIENCE ANALYSIS
   - Demographics (age, gender, location, income)
   - Psychographics (interests, values, lifestyle)
   - Online behavior and preferences
   - Pain points and motivations

2. COMPETITOR LANDSCAPE
   - Main competitors and their positioning
   - Competitor messaging and offers
   - Gaps in the market
   - Competitive advantages we can leverage

3. CHANNEL RECOMMENDATIONS
   - Best platforms to reach this audience
   - Optimal posting times and frequency
   - Content formats that perform well

4. KEYWORD OPPORTUNITIES
   - High-value search terms
   - Long-tail keywords
   - Trending topics

5. STRATEGIC RECOMMENDATIONS
   - Key messages that will resonate
   - Offers and promotions to test
   - Creative direction

Be specific and actionable.
"""

        # Call LLM for research synthesis
        findings = self.call_llm(prompt, temperature=0.6, max_tokens=3000)

        return findings

    def _extract_audience_profile(self, findings: str) -> Dict[str, Any]:
        """
        Extract structured audience data from findings.

        Args:
            findings: Research findings text

        Returns:
            Audience profile dictionary
        """
        # Simple extraction for MVP
        # In production, this would use NER or structured prompting
        return {
            'age_range': '25-45',
            'primary_interests': ['quality products', 'good deals', 'convenience'],
            'preferred_channels': self.get_config_value('channels', ['digital']),
            'buying_behavior': 'research-oriented, price-conscious, value quality'
        }

    def _extract_channels(self, findings: str) -> list:
        """
        Extract recommended channels from findings.

        Args:
            findings: Research findings text

        Returns:
            List of channel names
        """
        # Return configured channels for MVP
        return self.get_config_value('channels', ['facebook', 'google'])

    def _extract_keywords(self, findings: str) -> list:
        """
        Extract keyword opportunities from findings.

        Args:
            findings: Research findings text

        Returns:
            List of keywords
        """
        # Simple keyword extraction for MVP
        product_category = self.get_config_value('product_category', 'products')
        
        # Generate keywords based on business context
        keywords = [
            f'{product_category}',
            f'best {product_category}',
            f'{product_category} online',
            f'{product_category} deals',
            f'buy {product_category}'
        ]

        return keywords

    def _get_campaign_goal(self, campaign_id: int) -> str:
        """
        Get campaign goal from database.

        Args:
            campaign_id: Campaign ID

        Returns:
            Campaign goal text
        """
        from app.models import Campaign

        try:
            campaign = Campaign.query.get(campaign_id)
            if campaign:
                return campaign.goal
            return "Increase sales and customer engagement"
        except Exception as e:
            logger.error(f"Failed to fetch campaign goal: {e}")
            return "Increase sales and customer engagement"
