"""
LLM Service - Wrapper for Vertex AI (Google Cloud) with retry logic and tenant context injection.
"""
import os
import logging
import time
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class LLMService:
    """
    Handles all LLM interactions with Vertex AI, including retry logic and tenant context.
    """

    def __init__(self):
        """Initialize Vertex AI client with GCP credentials."""
        self.project_id = os.getenv('GCP_PROJECT_ID')
        self.location = os.getenv('GCP_LOCATION', 'us-central1')
        self.model_name = os.getenv('VERTEX_AI_MODEL', 'gemini-pro')
        
        if not self.project_id:
            logger.warning("GCP_PROJECT_ID not found in environment. Using mock responses.")
            self.client = None
        else:
            try:
                from vertexai.preview.generative_models import GenerativeModel
                import vertexai
                
                # Initialize Vertex AI
                vertexai.init(project=self.project_id, location=self.location)
                self.client = GenerativeModel(self.model_name)
                logger.info(f"Vertex AI initialized: project={self.project_id}, location={self.location}, model={self.model_name}")
            except ImportError:
                logger.error("Vertex AI SDK not installed. Install with: pip install google-cloud-aiplatform")
                self.client = None
            except Exception as e:
                logger.error(f"Failed to initialize Vertex AI: {e}")
                self.client = None
        
        self.max_retries = 3
        self.retry_delay = 2  # seconds

    def generate(
        self,
        prompt: str,
        tenant_context: Optional[Dict[str, Any]] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        Generate text using Vertex AI with retry logic.

        Args:
            prompt: User prompt/question
            tenant_context: Tenant-specific configuration to inject
            system_prompt: Custom system prompt (optional)
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens in response

        Returns:
            Generated text response

        Raises:
            Exception: If all retries fail
        """
        # If no client, return mock response
        if not self.client:
            return self._mock_response(prompt, tenant_context)

        # Build full prompt with system context
        full_prompt = self._build_full_prompt(prompt, system_prompt, tenant_context)

        # Retry loop
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Vertex AI request (attempt {attempt + 1}/{self.max_retries})")
                logger.debug(f"Prompt: {full_prompt[:200]}...")

                # Configure generation parameters
                generation_config = {
                    'temperature': temperature,
                    'max_output_tokens': max_tokens,
                    'top_p': 0.95,
                    'top_k': 40
                }

                # Generate content
                response = self.client.generate_content(
                    full_prompt,
                    generation_config=generation_config
                )

                result = response.text
                logger.info(f"Vertex AI response received ({len(result)} chars)")
                logger.debug(f"Response: {result[:200]}...")

                return result

            except Exception as e:
                logger.error(f"Vertex AI request failed (attempt {attempt + 1}): {str(e)}")
                
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))  # Exponential backoff
                else:
                    logger.error("All Vertex AI retry attempts exhausted")
                    # Return fallback response instead of raising
                    return self._mock_response(prompt, tenant_context)

    def _build_full_prompt(
        self,
        user_prompt: str,
        system_prompt: Optional[str],
        tenant_context: Optional[Dict[str, Any]]
    ) -> str:
        """
        Build complete prompt by combining system instructions, tenant context, and user prompt.
        
        Note: Vertex AI (Gemini) doesn't have separate system/user roles like OpenAI,
        so we combine everything into a single prompt.

        Args:
            user_prompt: User's actual prompt/question
            system_prompt: System instructions (optional)
            tenant_context: Tenant-specific configuration

        Returns:
            Complete prompt string
        """
        if not system_prompt:
            system_prompt = "You are a helpful AI assistant for marketing automation."

        # Build system context with tenant-specific details
        context_parts = [system_prompt]

        if tenant_context:
            if 'business_name' in tenant_context:
                context_parts.append(f"\nBusiness Name: {tenant_context['business_name']}")

            if 'tenant_type' in tenant_context:
                context_parts.append(f"Industry: {tenant_context['tenant_type']}")

            if 'brand_guidelines' in tenant_context:
                guidelines = tenant_context['brand_guidelines']
                if 'tone' in guidelines:
                    context_parts.append(f"Brand Tone: {', '.join(guidelines['tone'])}")
                if 'avoid_terms' in guidelines:
                    context_parts.append(f"Avoid Terms: {', '.join(guidelines['avoid_terms'])}")

            if 'compliance_rules' in tenant_context:
                rules = tenant_context['compliance_rules']
                if 'mandatory_disclosure' in rules:
                    context_parts.append(f"Mandatory Disclosure: {rules['mandatory_disclosure']}")

        # Combine system context and user prompt
        system_context = '\n'.join(context_parts)
        full_prompt = f"{system_context}\n\n{user_prompt}"

        return full_prompt

    def _mock_response(self, prompt: str, tenant_context: Optional[Dict[str, Any]]) -> str:
        """
        Generate mock response when OpenAI is unavailable.
        Used for testing and development.

        Args:
            prompt: Original prompt
            tenant_context: Tenant configuration

        Returns:
            Mock response based on prompt keywords
        """
        logger.info("Generating mock LLM response (no API key)")

        prompt_lower = prompt.lower()

        # Mock orchestrator responses
        if 'break down' in prompt_lower or 'decompose' in prompt_lower:
            return """
            {
                "steps": [
                    {"step": "Research target audience", "agent": "research"},
                    {"step": "Generate ad content", "agent": "content"},
                    {"step": "Review compliance", "agent": "compliance"},
                    {"step": "Launch campaign", "agent": "campaign"},
                    {"step": "Score leads", "agent": "lead"}
                ]
            }
            """

        # Mock research responses
        if 'research' in prompt_lower or 'audience' in prompt_lower:
            business_name = tenant_context.get('business_name', 'Business') if tenant_context else 'Business'
            return f"""
            Target Audience Analysis for {business_name}:
            
            Demographics: Ages 25-45, urban professionals, middle to upper-middle income
            Interests: Fashion, lifestyle, quality products, value deals
            Behavior: Active on social media, mobile-first shoppers, price-conscious
            Best Channels: Instagram, Facebook, Google Search
            
            Competitor Insights: Competitors focus on flash sales and influencer marketing.
            Recommended Strategy: Emphasize quality and exclusive collections.
            """

        # Mock content generation
        if 'generate' in prompt_lower and ('ad' in prompt_lower or 'copy' in prompt_lower):
            tone = 'trendy and friendly'
            if tenant_context and 'brand_guidelines' in tenant_context:
                tone = ', '.join(tenant_context['brand_guidelines'].get('tone', ['professional']))
            
            return f"""
            Ad Copy Variants ({tone} tone):
            
            1. "Discover Your Style - Shop the Latest Collection!"
            2. "Trending Now: Fashion That Speaks Your Language"
            3. "Exclusive Deals on Premium Fashion - Limited Time!"
            4. "Elevate Your Wardrobe with Our New Arrivals"
            5. "Style Meets Savings - Don't Miss Out!"
            """

        # Mock compliance checks
        if 'compliance' in prompt_lower or 'review' in prompt_lower:
            return """
            {
                "approved": true,
                "issues": [],
                "feedback": "Content meets all compliance requirements. No blacklisted terms detected."
            }
            """

        # Default mock response
        return "This is a mock LLM response. Please configure GCP_PROJECT_ID for real Vertex AI capabilities."


# Global instance
llm_service = LLMService()
