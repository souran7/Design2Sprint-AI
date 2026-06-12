from abc import ABC, abstractmethod
from typing import Union, TypeVar, Type, Optional
from pydantic import BaseModel
from app.schemas.enterprise_schema import ProjectContext

T = TypeVar('T', bound=BaseModel)

class BaseAIProvider(ABC):
    @abstractmethod
    async def generate_pydantic_async(
        self, 
        prompt: Union[str, list], 
        schema: Type[T],
        context: ProjectContext,
        stage_name: str,
        retries: int = 2
    ) -> Optional[T]:
        """Generate a validated Pydantic model response from the given prompt."""
        pass
