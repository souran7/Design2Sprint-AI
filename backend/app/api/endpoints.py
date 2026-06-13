import os
import shutil
from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Request, Form
from sqlalchemy.orm import Session
from app.models.database import get_db
from app.models.models import Project, DesignFile, AgileArtifact
from app.schemas.schemas import ProjectResponse, UploadResponse, AgileArtifactSchema, ProjectStatusResponse
from app.worker.tasks import process_design_files

router = APIRouter()

UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", response_model=UploadResponse)
async def upload_designs(
    files: List[UploadFile] = File(...), 
    generation_mode: str = Form("Standard"),
    db: Session = Depends(get_db)
):
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    # Create a new project
    project = Project(name=f"Project {len(files)} files", generation_mode=generation_mode)
    db.add(project)
    db.commit()
    db.refresh(project)

    file_records = []
    file_paths = []
    
    for file in files:
        file_path = os.path.join(UPLOAD_DIR, f"{project.id}_{file.filename}")
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        design_file = DesignFile(
            project_id=project.id,
            filename=file.filename,
            file_path=file_path
        )
        db.add(design_file)
        file_records.append(design_file)
        file_paths.append(file_path)

    db.commit()

    # Trigger Celery task
    task = process_design_files.delay(str(project.id), file_paths)
    
    from app.worker.progress import redis_client
    if redis_client:
        redis_client.setex(f"task:{project.id}", 86400, task.id)

    return UploadResponse(project_id=project.id, message="Upload successful, processing started")

@router.post("/project/{project_id}/cancel")
def cancel_project(project_id: UUID, db: Session = Depends(get_db)):
    from app.worker.progress import redis_client, update_progress
    from app.worker.celery import celery
    
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if project.status in ["completed", "failed"]:
        return {"message": "Project already finished"}

    if redis_client:
        # Set a cancellation flag that the async watcher task will detect and cancel gracefully
        redis_client.setex(f"cancel:{project_id}", 86400, "1")
        
        # We NO LONGER call celery.control.revoke(terminate=True) here.
        # On Windows solo pools, SIGKILL triggers a worker shutdown (Warm/Cold shutdown)
        # which breaks the entire Celery process. The cancel_watcher in tasks.py handles it cleanly.
        
    project.status = "failed"
    db.commit()
    
    update_progress(str(project.id), "Canceled by User", 100, error="Pipeline canceled by user")
        
    return {"message": "Project canceled"}

@router.get("/project/{project_id}")
def get_project(project_id: UUID, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # In legacy schemas we parsed this out, but now we just return the massive blueprint JSON directly.
    return {
        "id": project.id,
        "name": project.name,
        "status": project.status,
        "created_at": project.created_at,
        "enterprise_blueprint": project.enterprise_blueprint
    }

@router.get("/project/{project_id}/status", response_model=ProjectStatusResponse)
def get_project_status(project_id: UUID, db: Session = Depends(get_db)):
    from app.worker.progress import redis_client, PIPELINE_STAGES
    import json
    
    if redis_client:
        data = redis_client.get(f"progress:{project_id}")
        if data:
            return json.loads(data)
            
    # Fallback to DB
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    stages_data = [{"name": s, "status": "completed" if project.status == "completed" else "pending"} for s in PIPELINE_STAGES]
    
    return ProjectStatusResponse(
        project_id=str(project.id),
        status=project.status,
        progress=100 if project.status == "completed" else 0,
        current_stage="Completed" if project.status == "completed" else "Pending",
        stages=stages_data,
        error_message=None
    )

@router.get("/project/{project_id}/stream")
async def stream_project_status(project_id: UUID, request: Request, db: Session = Depends(get_db)):
    from sse_starlette.sse import EventSourceResponse
    from app.worker.progress import redis_client, PIPELINE_STAGES
    import json
    import asyncio

    async def event_generator():
        last_progress = -1
        while True:
            if await request.is_disconnected():
                break

            if redis_client:
                data = redis_client.get(f"progress:{project_id}")
                if data:
                    parsed = json.loads(data)
                    current_progress = parsed.get("progress", 0)
                    
                    if current_progress != last_progress:
                        last_progress = current_progress
                        yield {"data": data}
                    
                    if current_progress >= 100 or parsed.get("status") in ["error", "failed"]:
                        break
                else:
                    # Fallback to DB if redis key is gone
                    project = db.query(Project).filter(Project.id == project_id).first()
                    if project:
                        if project.status in ["completed", "failed"]:
                            fallback_data = json.dumps({
                                "project_id": str(project.id),
                                "status": project.status,
                                "progress": 100 if project.status == "completed" else 0,
                                "current_stage": "Completed" if project.status == "completed" else "Failed",
                                "stages": [{"name": s, "status": "completed" if project.status == "completed" else "pending"} for s in PIPELINE_STAGES]
                            })
                            yield {"data": fallback_data}
                            break
                        elif project.status in ["pending", "processing"]:
                            current_progress = 0
                            if current_progress != last_progress:
                                last_progress = current_progress
                                fallback_data = json.dumps({
                                    "project_id": str(project.id),
                                    "status": project.status,
                                    "progress": 0,
                                    "current_stage": "Queued",
                                    "stages": [{"name": s, "status": "pending"} for s in PIPELINE_STAGES]
                                })
                                yield {"data": fallback_data}
            
            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())
