import time
import logging
from typing import Dict, Any, Optional
from app.schemas.enterprise_schema import ProjectContext

logger = logging.getLogger(__name__)

# Strict Budget Limits
MAX_TOKENS_PER_PROJECT = 300_000
MAX_CALLS_PER_PROJECT = 6
MAX_COST_PER_PROJECT = 1.0 # $1.0 USD limit

class QuotaExceededException(Exception):
    pass

class ObservabilityService:
    @staticmethod
    def track_stage_start(stage_name: str) -> float:
        """Starts tracking time for a specific stage."""
        logger.info(f"[STAGE START] {stage_name}")
        return time.time()

    @staticmethod
    def track_stage_end(
        context: ProjectContext,
        stage_name: str,
        start_time: float,
        model_used: str,
        token_estimate: int,
        retries: int = 0,
        parsing_failures: int = 0,
        avg_confidence: Optional[float] = None,
        error: Optional[str] = None
    ):
        """Records telemetry and latency for a completed stage."""
        latency = round(time.time() - start_time, 2)
        
        # Approximate cost (Gemini 2.5 Flash: $0.075 / 1M tokens approx)
        cost_estimate = (token_estimate / 1_000_000) * 0.075
        
        context.observability.total_gemini_calls += 1
        context.observability.total_tokens_used += token_estimate
        context.observability.estimated_cost_usd += cost_estimate
        
        log_entry = {
            "stage": stage_name,
            "latency_seconds": latency,
            "model": model_used,
            "token_estimate": token_estimate,
            "cost_estimate": cost_estimate,
            "retries": retries,
            "parsing_failures": parsing_failures,
            "avg_confidence": avg_confidence,
            "error": error
        }
        
        if error:
            logger.error(f"[STAGE FAILED] {stage_name} in {latency}s | Error: {error}")
        else:
            logger.info(f"[STAGE COMPLETE] {stage_name} in {latency}s | Retries: {retries} | Tokens: {token_estimate} | Total Calls: {context.observability.total_gemini_calls}")
            
        context.observability.logs.append(log_entry)

        # Enforce Budgets
        if context.observability.total_gemini_calls > MAX_CALLS_PER_PROJECT:
            raise QuotaExceededException(f"Project exceeded MAX_CALLS_PER_PROJECT ({MAX_CALLS_PER_PROJECT}). Stopping to prevent token burnout.")
        if context.observability.total_tokens_used > MAX_TOKENS_PER_PROJECT:
            raise QuotaExceededException(f"Project exceeded MAX_TOKENS_PER_PROJECT ({MAX_TOKENS_PER_PROJECT}). Stopping to prevent token burnout.")
        if context.observability.estimated_cost_usd > MAX_COST_PER_PROJECT:
            raise QuotaExceededException(f"Project exceeded MAX_COST_PER_PROJECT (${MAX_COST_PER_PROJECT}). Stopping to prevent token burnout.")
