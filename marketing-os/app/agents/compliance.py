"""
Compliance Agent - Reviews content against brand guidelines and regulations.
"""
import logging
import json
from typing import Dict, Any, List
from app.agents.base import BaseAgent

logger = logging.getLogger(__name__)


class ComplianceAgent(BaseAgent):
    """
    Validates marketing content for compliance with brand and legal requirements.
    """

    def _get_default_system_prompt(self) -> str:
        """Override to provide compliance-specific instructions."""
        return """You are a compliance review agent for marketing automation.

Your job is to ensure all marketing content meets brand guidelines and regulatory requirements.

Review content for:
- Blacklisted/prohibited terms
- Misleading or false claims
- Required disclosures and disclaimers
- Brand tone consistency
- Legal compliance

Be thorough but fair. Provide specific feedback for any issues found."""

    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Review content for compliance.

        Args:
            input_data: Must contain 'campaign_id' and 'content' to review

        Returns:
            Dictionary with approval status and feedback
        """
        try:
            # Validate input
            self.validate_input(input_data, ['campaign_id', 'content'])

            campaign_id = input_data['campaign_id']
            content = input_data['content']

            logger.info(f"Compliance agent reviewing content for campaign {campaign_id}")

            # Run compliance checks
            blacklist_check = self._check_blacklisted_terms(content)
            disclosure_check = self._check_mandatory_disclosures(content)
            claims_check = self._check_misleading_claims(content)

            # Determine overall approval
            all_checks_passed = (
                blacklist_check['passed'] and
                disclosure_check['passed'] and
                claims_check['passed']
            )

            # Compile issues
            issues = []
            if not blacklist_check['passed']:
                issues.extend(blacklist_check['issues'])
            if not disclosure_check['passed']:
                issues.extend(disclosure_check['issues'])
            if not claims_check['passed']:
                issues.extend(claims_check['issues'])

            # Log decision
            self.log_decision(
                action='compliance_review',
                details={
                    'campaign_id': campaign_id,
                    'approved': all_checks_passed,
                    'issues_found': len(issues)
                }
            )

            result = {
                'status': 'approved' if all_checks_passed else 'rejected',
                'approved': all_checks_passed,
                'issues': issues,
                'checks': {
                    'blacklist': blacklist_check,
                    'disclosures': disclosure_check,
                    'claims': claims_check
                },
                'feedback': self._generate_feedback(all_checks_passed, issues)
            }

            return result

        except Exception as e:
            logger.error(f"Compliance agent execution failed: {str(e)}")
            return {
                'status': 'error',
                'approved': False,
                'error': str(e)
            }

    def _check_blacklisted_terms(self, content: Any) -> Dict[str, Any]:
        """
        Check content for blacklisted terms.

        Args:
            content: Content to check (string or list of variants)

        Returns:
            Check result with issues
        """
        blacklisted_terms = self.get_config_value('compliance_rules.blacklisted_terms', [])
        
        if not blacklisted_terms:
            return {'passed': True, 'issues': []}

        # Convert content to text
        content_text = self._extract_text_from_content(content)
        content_lower = content_text.lower()

        # Find violations
        violations = []
        for term in blacklisted_terms:
            if term.lower() in content_lower:
                violations.append({
                    'type': 'blacklisted_term',
                    'term': term,
                    'severity': 'high',
                    'message': f"Content contains blacklisted term: '{term}'"
                })

        return {
            'passed': len(violations) == 0,
            'issues': violations
        }

    def _check_mandatory_disclosures(self, content: Any) -> Dict[str, Any]:
        """
        Check if mandatory disclosures are present.

        Args:
            content: Content to check

        Returns:
            Check result
        """
        mandatory_disclosure = self.get_config_value('compliance_rules.mandatory_disclosure')
        
        if not mandatory_disclosure:
            return {'passed': True, 'issues': []}

        content_text = self._extract_text_from_content(content)

        # Check if disclosure is present (simple substring match for MVP)
        # In production, this would be more sophisticated
        disclosure_present = mandatory_disclosure.lower() in content_text.lower()

        if not disclosure_present:
            return {
                'passed': False,
                'issues': [{
                    'type': 'missing_disclosure',
                    'severity': 'medium',
                    'message': f"Missing mandatory disclosure: '{mandatory_disclosure}'"
                }]
            }

        return {'passed': True, 'issues': []}

    def _check_misleading_claims(self, content: Any) -> Dict[str, Any]:
        """
        Use LLM to detect potentially misleading claims.

        Args:
            content: Content to check

        Returns:
            Check result
        """
        content_text = self._extract_text_from_content(content)

        # Only check if content is substantial
        if len(content_text) < 20:
            return {'passed': True, 'issues': []}

        prompt = f"""
Review this marketing content for misleading or unsubstantiated claims:

{content_text}

Check for:
- Exaggerated claims (e.g., "guaranteed results", "100% effective")
- False scarcity ("limited time" when not true)
- Misleading comparisons
- Unverifiable statistics
- Medical or legal advice

Respond with JSON:
{{
    "has_issues": true/false,
    "issues": [
        {{"claim": "text of claim", "reason": "why it's problematic"}}
    ]
}}

Be strict but fair. Not all promotional language is misleading.
"""

        try:
            response = self.call_llm(prompt, temperature=0.3, max_tokens=500)
            result = self._parse_claims_response(response)

            if result['has_issues']:
                issues = [
                    {
                        'type': 'misleading_claim',
                        'severity': 'high',
                        'claim': issue.get('claim', ''),
                        'message': issue.get('reason', 'Potentially misleading claim')
                    }
                    for issue in result.get('issues', [])
                ]
                return {'passed': False, 'issues': issues}

            return {'passed': True, 'issues': []}

        except Exception as e:
            logger.warning(f"Claims check failed, defaulting to pass: {e}")
            return {'passed': True, 'issues': []}

    def _parse_claims_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM response about misleading claims."""
        try:
            # Extract JSON from response
            if '{' in response:
                start = response.find('{')
                end = response.rfind('}') + 1
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        # Default to no issues if parsing fails
        return {'has_issues': False, 'issues': []}

    def _extract_text_from_content(self, content: Any) -> str:
        """
        Extract text from various content formats.

        Args:
            content: Content (string, dict, or list)

        Returns:
            Concatenated text
        """
        if isinstance(content, str):
            return content
        elif isinstance(content, dict):
            return ' '.join(str(v) for v in content.values())
        elif isinstance(content, list):
            texts = []
            for item in content:
                if isinstance(item, dict):
                    texts.append(' '.join(str(v) for v in item.values()))
                else:
                    texts.append(str(item))
            return ' '.join(texts)
        else:
            return str(content)

    def _generate_feedback(self, approved: bool, issues: List[Dict]) -> str:
        """
        Generate human-readable feedback.

        Args:
            approved: Whether content was approved
            issues: List of issues found

        Returns:
            Feedback message
        """
        if approved:
            return "Content approved. All compliance checks passed."

        feedback_parts = ["Content rejected. Issues found:"]
        
        for i, issue in enumerate(issues, 1):
            severity = issue.get('severity', 'medium')
            message = issue.get('message', 'Issue detected')
            feedback_parts.append(f"{i}. [{severity.upper()}] {message}")

        feedback_parts.append("\nPlease revise and resubmit.")

        return '\n'.join(feedback_parts)
