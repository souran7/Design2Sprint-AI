import json
import redis
import logging

logger = logging.getLogger(__name__)

# Reusing the existing redis connection string pattern (localhost:6379)
try:
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
except Exception as e:
    logger.error(f"Failed to connect to Redis for progress tracking: {e}")
    redis_client = None

PIPELINE_STAGES = [
    "Upload Complete",
    "Running OCR & Chunking",
    "Pre-Flight Classification",
    "Product Understanding",
    "Solution Sizing",
    "System Design",
    "Delivery Planning",
    "Final Validation & Pruning",
    "Completed"
]

def update_progress(project_id: str, stage_name: str, percent: int, error: str = None):
    """
    Writes the current progress state to Redis.
    The FastAPI endpoints will read this key to serve SSE or REST responses.
    """
    if not redis_client:
        logger.warning("Redis client not available, skipping progress update.")
        return

    stages_data = []
    stage_found = False

    for s in PIPELINE_STAGES:
        if s == stage_name:
            stage_found = True
            stages_data.append({"name": s, "status": "active" if percent < 100 else "completed"})
        elif not stage_found:
            stages_data.append({"name": s, "status": "completed"})
        else:
            stages_data.append({"name": s, "status": "pending"})

    payload = {
        "project_id": project_id,
        "status": "error" if error else "processing" if percent < 100 else "completed",
        "progress": percent,
        "current_stage": stage_name,
        "stages": stages_data,
        "error_message": error
    }

    try:
        redis_client.setex(f"progress:{project_id}", 3600, json.dumps(payload))
    except Exception as e:
        logger.error(f"Failed to write progress to Redis: {e}")
