import os
from app.schemas.enterprise_schema import ProjectContext, SystemDesignContext
from app.ai.providers.gemini_provider import GeminiProvider
from app.services.observability_service import ObservabilityService

class SystemDesignService:
    def __init__(self, provider: GeminiProvider):
        self.provider = provider

    def _read_prompt(self, filename: str) -> str:
        try:
            path = os.path.join(os.getcwd(), "app", "prompts", "shared", filename)
            with open(path, "r") as f:
                return f.read()
        except:
            return ""

    async def design_system(self, context: ProjectContext) -> SystemDesignContext:
        # If generation mode is quick, we keep it ultra light
        mode = context.generation_mode
        if mode == "Quick":
            prompt_depth = "Keep the architecture extremely simple. Only return the bare minimum components."
        else:
            prompt_depth = "Design a robust architecture matching the enterprise standards."

        arch_rules = self._read_prompt("architecture_rules.md")
        scale_rules = self._read_prompt("scaling_rules.md")
        
        sizing_info = ""
        if context.solution_sizing:
            sizing_info = f"""
            DETERMINISTIC CONSTRAINTS:
            - Product Scale: {context.solution_sizing.product_scale}
            - Base Architecture: {context.solution_sizing.architecture_recommendation}
            - Max Team Size: {context.solution_sizing.estimated_engineers_max}
            """
            
        product_summary = context.unified_product.product_summary if context.unified_product else "Unknown Product"

        prompt = f"""
        You are a Principal Cloud Architect.
        Design the technical system for this product: "{product_summary}"
        
        {sizing_info}
        
        {arch_rules}
        {scale_rules}
        
        {prompt_depth}
        """
        
        result = await self.provider.generate_pydantic_async(
            prompt=prompt,
            schema=SystemDesignContext,
            context=context,
            stage_name="System Design",
            retries=3
        )
        
        if not result:
            raise Exception("Failed to generate System Design from Gemini.")
            
        return result
