from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

class StorySchema(BaseModel):
    id: str
    title: str
    target_persona: str
    description: str
    acceptance_criteria: List[str]
    technical_tasks: List[str]
    edge_cases: List[str]

class AgileArtifactSchema(BaseModel):
    epic_name: str
    stories: List[StorySchema]

class ProjectResponse(BaseModel):
    id: UUID
    name: str
    status: str
    created_at: datetime
    agile_artifacts: Optional[List[AgileArtifactSchema]] = []
    
    # Master Enterprise Architecture Payload
    enterprise_blueprint: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

class ProjectStatusResponse(BaseModel):
    project_id: str
    status: str
    progress: int
    current_stage: str
    stages: List[Dict[str, str]]
    error_message: Optional[str] = None

class UploadResponse(BaseModel):
    project_id: UUID
    message: str
