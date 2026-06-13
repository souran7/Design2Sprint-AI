import os
import json
import time
import logging
from typing import Dict, Any, Union, TypeVar, Type, Optional
from dotenv import load_dotenv
import google.generativeai as genai
from pydantic import BaseModel, ValidationError
from .base_provider import BaseAIProvider
from app.services.observability_service import ObservabilityService
from app.schemas.enterprise_schema import ProjectContext

load_dotenv()
logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
else:
    logger.warning("GEMINI_API_KEY is not set.")

T = TypeVar('T', bound=BaseModel)

class GeminiProvider(BaseAIProvider):
    def __init__(self, model_name: str = "gemini-2.5-flash"):
        self.model_name = model_name
        self.is_configured = bool(GEMINI_API_KEY)
        if self.is_configured:
            self.model = genai.GenerativeModel(self.model_name)

    def clean_json_response(self, text: str) -> str:
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()

    async def generate_pydantic_async(
        self, 
        prompt: Union[str, list], 
        schema: Type[T],
        context: ProjectContext,
        stage_name: str,
        retries: int = 5
    ) -> Optional[T]:
        
        # Override caller's low retry count to prevent failure during heavy rate limiting
        if context.generation_mode == "Quick":
            retries = 2
        elif context.generation_mode == "Standard":
            retries = 4
        else:
            retries = 6
        
        if not self.is_configured:
            logger.error("GEMINI_API_KEY missing. Cannot execute pipeline.")
            return None

        start_time = ObservabilityService.track_stage_start(stage_name)
        parsing_failures = 0
        last_error = None
        
        # Generation config to force JSON
        config = genai.GenerationConfig(
            response_mime_type="application/json"
        )
        
        # Inject schema structure into prompt if it's a list
        schema_json = schema.model_json_schema()
        schema_instruction = f"IMPORTANT: You must return strict JSON matching this schema exactly:\n{json.dumps(schema_json, indent=2)}"
        
        if isinstance(prompt, list):
            prompt.insert(0, schema_instruction)
        else:
            prompt = f"{schema_instruction}\n\n{prompt}"

        for attempt in range(retries + 1):
            try:
                response = await self.model.generate_content_async(prompt, generation_config=config)
                clean_text = self.clean_json_response(response.text)
                
                parsed_data = json.loads(clean_text)
                validated_model = schema.model_validate(parsed_data)
                
                # Success
                ObservabilityService.track_stage_end(
                    context=context,
                    stage_name=stage_name,
                    start_time=start_time,
                    model_used=self.model_name,
                    token_estimate=len(str(prompt)) // 4,
                    retries=attempt,
                    parsing_failures=parsing_failures
                )
                return validated_model
                
            except json.JSONDecodeError as e:
                parsing_failures += 1
                last_error = f"JSON Decode Error: {str(e)}"
                logger.warning(f"[{stage_name}] JSON Decode failed on attempt {attempt+1}. Retrying...")
                
            except ValidationError as e:
                parsing_failures += 1
                last_error = f"Pydantic Validation Error: {str(e)}"
                logger.warning(f"[{stage_name}] Schema validation failed on attempt {attempt+1}: {str(e)}. Retrying...")
                
                # Append the specific validation error to the prompt for the next try
                if isinstance(prompt, list):
                    prompt.append(f"PREVIOUS ATTEMPT FAILED SCHEMA VALIDATION: {str(e)}\nFIX IT.")
                else:
                    prompt += f"\nPREVIOUS ATTEMPT FAILED SCHEMA VALIDATION: {str(e)}\nFIX IT."

            except Exception as e:
                error_msg = str(e)
                if "429" in error_msg and ("Quota exceeded" in error_msg or "rate limit" in error_msg.lower()):
                    import re
                    import asyncio
                    match = re.search(r"Please retry in ([\d\.]+)s", error_msg)
                    if match:
                        sleep_time = float(match.group(1)) + 2.0  # Add 2 seconds buffer
                    else:
                        sleep_time = 45.0  # fallback
                    logger.warning(f"[{stage_name}] 429 Quota Exceeded. Sleeping for {sleep_time:.1f}s before retrying (Attempt {attempt+1})...")
                    await asyncio.sleep(sleep_time)
                    continue  # Try again

                last_error = error_msg
                logger.error(f"[{stage_name}] API Error: {error_msg}")
                break

        # If we exhausted retries
        ObservabilityService.track_stage_end(
            context=context,
            stage_name=stage_name,
            start_time=start_time,
            model_used=self.model_name,
            token_estimate=len(str(prompt)) // 4,
            retries=retries,
            parsing_failures=parsing_failures,
            error=last_error
        )
        return None
