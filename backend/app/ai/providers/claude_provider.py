import os
import logging
from typing import Union, TypeVar, Type, Optional
from pydantic import BaseModel
from .base_provider import BaseAIProvider
from app.schemas.enterprise_schema import ProjectContext

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)

class ClaudeProvider(BaseAIProvider):
    """
    Shell implementation for Anthropic Claude.
    """
    def __init__(self, model_name: str = "claude-3-5-sonnet-20240620"):
        self.model_name = model_name
        self.is_configured = bool(os.getenv("ANTHROPIC_API_KEY"))

    async def generate_pydantic_async(
        self, 
        prompt: Union[str, list], 
        schema: Type[T],
        context: ProjectContext,
        stage_name: str,
        retries: int = 2
    ) -> Optional[T]:
        
        if not self.is_configured:
            logger.error("ANTHROPIC_API_KEY missing. Cannot execute pipeline.")
            return None
            
        logger.info(f"[{stage_name}] Executing Claude Provider with model {self.model_name}")
        return None
