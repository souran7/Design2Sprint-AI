import logging
from typing import List
from app.schemas.enterprise_schema import ProjectContext, UnifiedProductContext
from app.ai.providers.gemini_provider import GeminiProvider

logger = logging.getLogger(__name__)

class ProductUnderstandingService:
    def __init__(self, provider: GeminiProvider):
        self.provider = provider

    async def analyze(self, chunks: List[str], context: ProjectContext) -> UnifiedProductContext:
        classification_context = ""
        if context.unified_product and context.unified_product.classification:
            cls = context.unified_product.classification
            classification_context = f"\nPre-Flight Classification: {cls.primary_category} App. Layout: {cls.layout_style}."

        prompt = f"""
        You are an elite Product Manager & UX Architect.
        Analyze the provided UI screenshots and extract the product requirements.
        {classification_context}

        Infer the domain, core workflows, key features, and user personas.
        Crucially, generate the 'ba_user_stories' acting as a Business Analyst. For each story:
        - Identify the Persona.
        - Write a classic agile story_statement ("As a user, I want to..., so that...").
        - List specific business_rules (constraints, edge cases, validations).
        - Write detailed acceptance_criteria in BDD format (Given, When, Then).
        - List any out_of_scope items to prevent scope creep.
        """
        
        prompt_list = [prompt] + chunks
        
        result = await self.provider.generate_pydantic_async(
            prompt=prompt_list,
            schema=UnifiedProductContext,
            context=context,
            stage_name="Product Understanding",
            retries=3
        )
        
        if not result:
            raise Exception("Failed to generate Product Understanding from Gemini.")
            
        # Carry over the classification
        if context.unified_product and context.unified_product.classification:
            result.classification = context.unified_product.classification
            
        return result
