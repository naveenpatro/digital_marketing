"""
Content Agent - Generates marketing content (ads, emails, social posts).
"""
import logging
from typing import Dict, Any, List
from app.agents.base import BaseAgent

logger = logging.getLogger(__name__)


class ContentAgent(BaseAgent):
    """
    Creates marketing copy following brand guidelines.
    """

    def _get_default_system_prompt(self) -> str:
        """Override to provide content-specific instructions."""
        return """You are a creative copywriting agent for marketing automation.

Your job is to generate compelling marketing content that drives action.

Guidelines:
- Follow the brand tone and style
- Avoid blacklisted terms
- Create multiple variants for A/B testing
- Include clear calls-to-action
- Keep copy concise and impactful

Content types: ad copy, email subject lines, email body text, social media posts."""

    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate marketing content.

        Args:
            input_data: Must contain 'campaign_id', 'description', and optionally 'content_type'

        Returns:
            Dictionary with generated content variants
        """
        try:
            # Validate input
            self.validate_input(input_data, ['campaign_id', 'description'])

            campaign_id = input_data['campaign_id']
            description = input_data['description']
            content_type = input_data.get('content_type', 'ad_copy')  # ad_copy, email, social

            logger.info(f"Content agent generating {content_type} for campaign {campaign_id}")

            # Get campaign context
            campaign_goal = self._get_campaign_goal(campaign_id)

            # Generate content variants
            if content_type == 'ad_copy':
                content_variants = self._generate_ad_copy(campaign_goal, description)
            elif content_type == 'email':
                content_variants = self._generate_email(campaign_goal, description)
            elif content_type == 'social':
                content_variants = self._generate_social_posts(campaign_goal, description)
            else:
                content_variants = self._generate_ad_copy(campaign_goal, description)

            # Submit to compliance for review
            compliance_approved = self._submit_to_compliance(campaign_id, content_variants)

            if not compliance_approved:
                logger.warning("Content rejected by compliance, regenerating...")
                # In production, this would trigger regeneration with feedback
                # For MVP, we'll mark as needs revision
                status = 'needs_revision'
            else:
                status = 'approved'

            return {
                'status': status,
                'content_type': content_type,
                'variants': content_variants,
                'compliance_approved': compliance_approved,
                'variant_count': len(content_variants)
            }

        except Exception as e:
            logger.error(f"Content agent execution failed: {str(e)}")
            return {
                'status': 'failed',
                'error': str(e)
            }

    def _generate_ad_copy(self, goal: str, description: str) -> List[Dict[str, str]]:
        """
        Generate ad copy variants.

        Args:
            goal: Campaign goal
            description: Content focus

        Returns:
            List of ad copy variants
        """
        business_name = self.get_config_value('business_name', 'Business')
        tone = self.get_config_value('brand_guidelines.tone', ['professional'])
        avoid_terms = self.get_config_value('brand_guidelines.avoid_terms', [])

        prompt = f"""
Generate 10 different ad copy variants for this campaign:

Campaign Goal: {goal}
Content Focus: {description}

Brand Guidelines:
- Business Name: {business_name}
- Tone: {', '.join(tone)}
- NEVER use these terms: {', '.join(avoid_terms)}

Requirements for each variant:
- Headline (max 30 characters)
- Description (max 90 characters)
- Call-to-action

Format each variant as:
Variant N:
Headline: [headline]
Description: [description]
CTA: [call-to-action]

Make each variant unique with different angles and messaging approaches.
"""

        response = self.call_llm(prompt, temperature=0.8, max_tokens=2000)

        # Parse variants
        variants = self._parse_content_variants(response)

        return variants

    def _generate_email(self, goal: str, description: str) -> List[Dict[str, str]]:
        """
        Generate email content.

        Args:
            goal: Campaign goal
            description: Email purpose

        Returns:
            List of email variants
        """
        business_name = self.get_config_value('business_name', 'Business')
        tone = self.get_config_value('brand_guidelines.tone', ['professional'])

        prompt = f"""
Generate 5 email variants for this campaign:

Campaign Goal: {goal}
Email Purpose: {description}

Brand: {business_name}
Tone: {', '.join(tone)}

For each variant, provide:
- Subject line (compelling, max 50 chars)
- Preview text (max 100 chars)
- Email body (concise, action-oriented)

Format as:
Variant N:
Subject: [subject]
Preview: [preview]
Body: [body text]
"""

        response = self.call_llm(prompt, temperature=0.7, max_tokens=2500)

        # Parse variants
        variants = self._parse_email_variants(response)

        return variants

    def _generate_social_posts(self, goal: str, description: str) -> List[Dict[str, str]]:
        """
        Generate social media posts.

        Args:
            goal: Campaign goal
            description: Post theme

        Returns:
            List of social post variants
        """
        business_name = self.get_config_value('business_name', 'Business')
        tone = self.get_config_value('brand_guidelines.tone', ['professional'])
        channels = self.get_config_value('channels', ['social'])

        prompt = f"""
Generate 8 social media post variants:

Campaign Goal: {goal}
Theme: {description}

Brand: {business_name}
Tone: {', '.join(tone)}
Platforms: {', '.join(channels)}

For each post:
- Main text (engaging, max 280 chars for Twitter compatibility)
- Hashtags (3-5 relevant)
- Emoji usage (appropriate to tone)

Format as:
Variant N:
Post: [text]
Hashtags: [hashtags]
"""

        response = self.call_llm(prompt, temperature=0.8, max_tokens=2000)

        # Parse variants
        variants = self._parse_social_variants(response)

        return variants

    def _parse_content_variants(self, response: str) -> List[Dict[str, str]]:
        """Parse ad copy variants from LLM response."""
        variants = []
        
        # Simple parsing for MVP
        lines = response.split('\n')
        current_variant = {}
        
        for line in lines:
            line = line.strip()
            if line.startswith('Headline:'):
                current_variant['headline'] = line.replace('Headline:', '').strip()
            elif line.startswith('Description:'):
                current_variant['description'] = line.replace('Description:', '').strip()
            elif line.startswith('CTA:'):
                current_variant['cta'] = line.replace('CTA:', '').strip()
                if current_variant:
                    variants.append(current_variant)
                    current_variant = {}
        
        # Fallback if parsing fails
        if not variants:
            variants = self._get_fallback_ad_variants()
        
        return variants[:10]  # Limit to 10

    def _parse_email_variants(self, response: str) -> List[Dict[str, str]]:
        """Parse email variants from LLM response."""
        variants = []
        
        lines = response.split('\n')
        current_variant = {}
        
        for line in lines:
            line = line.strip()
            if line.startswith('Subject:'):
                current_variant['subject'] = line.replace('Subject:', '').strip()
            elif line.startswith('Preview:'):
                current_variant['preview'] = line.replace('Preview:', '').strip()
            elif line.startswith('Body:'):
                current_variant['body'] = line.replace('Body:', '').strip()
                if len(current_variant) >= 3:
                    variants.append(current_variant)
                    current_variant = {}
        
        if not variants:
            variants = self._get_fallback_email_variants()
        
        return variants[:5]

    def _parse_social_variants(self, response: str) -> List[Dict[str, str]]:
        """Parse social media post variants from LLM response."""
        variants = []
        
        lines = response.split('\n')
        current_variant = {}
        
        for line in lines:
            line = line.strip()
            if line.startswith('Post:'):
                current_variant['post'] = line.replace('Post:', '').strip()
            elif line.startswith('Hashtags:'):
                current_variant['hashtags'] = line.replace('Hashtags:', '').strip()
                if current_variant:
                    variants.append(current_variant)
                    current_variant = {}
        
        if not variants:
            variants = self._get_fallback_social_variants()
        
        return variants[:8]

    def _get_fallback_ad_variants(self) -> List[Dict[str, str]]:
        """Fallback ad variants if parsing fails."""
        return [
            {'headline': 'Shop Now', 'description': 'Discover amazing deals on quality products', 'cta': 'Shop Now'},
            {'headline': 'Limited Time', 'description': 'Exclusive offers you don\'t want to miss', 'cta': 'Get Deal'},
            {'headline': 'New Arrivals', 'description': 'Fresh styles just added to our collection', 'cta': 'Explore'}
        ]

    def _get_fallback_email_variants(self) -> List[Dict[str, str]]:
        """Fallback email variants if parsing fails."""
        return [
            {
                'subject': 'Exclusive Offer Inside',
                'preview': 'Check out our latest deals',
                'body': 'We have something special for you...'
            }
        ]

    def _get_fallback_social_variants(self) -> List[Dict[str, str]]:
        """Fallback social variants if parsing fails."""
        return [
            {'post': 'Discover something amazing today!', 'hashtags': '#shopping #deals #style'}
        ]

    def _submit_to_compliance(self, campaign_id: int, content_variants: List[Dict[str, str]]) -> bool:
        """
        Submit content to ComplianceAgent for review.

        Args:
            campaign_id: Campaign ID
            content_variants: Generated content

        Returns:
            True if approved, False otherwise
        """
        # For MVP, we'll do a simple check here
        # In production, this would queue a ComplianceAgent task
        
        blacklisted_terms = self.get_config_value('compliance_rules.blacklisted_terms', [])
        
        # Check all variants for blacklisted terms
        for variant in content_variants:
            content_text = ' '.join(str(v) for v in variant.values()).lower()
            for term in blacklisted_terms:
                if term.lower() in content_text:
                    logger.warning(f"Content contains blacklisted term: {term}")
                    return False
        
        return True

    def _get_campaign_goal(self, campaign_id: int) -> str:
        """Get campaign goal from database."""
        from app.models import Campaign
        
        try:
            campaign = Campaign.query.get(campaign_id)
            if campaign:
                return campaign.goal
            return "Increase engagement"
        except Exception as e:
            logger.error(f"Failed to fetch campaign goal: {e}")
            return "Increase engagement"
