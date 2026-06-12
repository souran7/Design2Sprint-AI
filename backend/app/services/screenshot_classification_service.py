from typing import List
from app.schemas.enterprise_schema import ProjectContext, AppClassification
from app.ai.providers.gemini_provider import GeminiProvider

class ScreenshotClassificationService:
    def __init__(self, provider: GeminiProvider):
        self.provider = provider

    async def classify(self, chunks: List[str], context: ProjectContext) -> AppClassification:
        prompt = """
        Analyze the provided UI screenshots and classify the product.
        
        Keep it ultra-fast and simple.
        """
        
        prompt_list = [prompt] + chunks[:2]
        
        result = await self.provider.generate_pydantic_async(
            prompt=prompt_list,
            schema=AppClassification,
            context=context,
            stage_name="Pre-Flight Classification",
            retries=2
        )
        
        return result or AppClassification(primary_category="Other", layout_style="Unknown", detected_screens=1)
