import asyncio
import logging
from app.worker.celery import celery
from app.models.database import SessionLocal
from app.models.models import Project, AgileArtifact, DesignFile
from app.worker.progress import update_progress
from app.schemas.enterprise_schema import ProjectContext, ObservabilityContext

# Import New Consolidated Services
from app.ai.providers.gemini_provider import GeminiProvider
from app.services.image_processing_service import chunk_image_for_analysis
from app.services.screenshot_classification_service import ScreenshotClassificationService
from app.services.product_understanding_service import ProductUnderstandingService
from app.services.solution_sizing_service import SolutionSizingService
from app.services.system_design_service import SystemDesignService
from app.services.delivery_planning_service import DeliveryPlanningService
from app.services.final_validation_service import FinalValidationService
from app.services.observability_service import QuotaExceededException

logger = logging.getLogger(__name__)

async def process_pipeline_async(project_id: str, generation_mode: str, file_paths: list, db) -> dict:
    context = ProjectContext(
        project_id=project_id, 
        generation_mode=generation_mode,
        observability=ObservabilityContext(generation_mode=generation_mode)
    )
    provider = GeminiProvider()
    
    # Instantiate Consolidated Services
    classification_svc = ScreenshotClassificationService(provider)
    understanding_svc = ProductUnderstandingService(provider)
    sizing_svc = SolutionSizingService(provider)
    design_svc = SystemDesignService(provider)
    delivery_svc = DeliveryPlanningService(provider)
    validation_svc = FinalValidationService()

    all_chunks = []
    
    # 1. OCR & Chunking
    update_progress(project_id, "Running OCR & Chunking", 5)
    for file_path in file_paths:
        logger.info(f"Chunking: {file_path}")
        image_data = chunk_image_for_analysis(file_path)
        all_chunks.extend(image_data["chunks"])
        
        design_file = db.query(DesignFile).filter(
            DesignFile.project_id == project_id, 
            DesignFile.file_path == file_path
        ).first()
        if design_file:
            design_file.file_metadata = image_data["metadata"]
            db.commit()

    try:
        # Stage 0: Pre-Flight Classification
        update_progress(project_id, "Pre-Flight Classification", 10)
        # We wrap in unified_product to pass the classification forward
        from app.schemas.enterprise_schema import UnifiedProductContext
        context.unified_product = UnifiedProductContext()
        context.unified_product.classification = await classification_svc.classify(all_chunks, context)

        # Stage 1: Product Understanding
        update_progress(project_id, "Product Understanding", 25)
        context.unified_product = await understanding_svc.analyze(all_chunks, context)

        # Stage 2: Solution Sizing (Deterministic)
        update_progress(project_id, "Solution Sizing", 40)
        context.solution_sizing = await sizing_svc.determine_scale(context)

        # Stage 3: System Design
        if generation_mode != "Quick":
            update_progress(project_id, "System Design", 60)
            context.system_design = await design_svc.design_system(context)

        # Stage 4: Delivery Planning
        update_progress(project_id, "Delivery Planning", 80)
        context.delivery_planning = await delivery_svc.plan_delivery(context)

        # Stage 5: Final Validation & Pruning
        update_progress(project_id, "Final Validation & Pruning", 95)
        context.final_validation = validation_svc.validate_and_prune(context)

    except QuotaExceededException as qe:
        logger.error(f"Quota Exceeded: {qe}")
        raise qe

    return context.model_dump()

@celery.task(name="app.worker.tasks.process_design_files")
def process_design_files(project_id: str, file_paths: list):
    db = SessionLocal()
    try:
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return "Project not found"
        
        project.status = "processing"
        generation_mode = project.generation_mode or "Standard"
        db.commit()

        update_progress(project_id, "Upload Complete", 2)

        # Run async pipeline safely
        blueprint_dump = asyncio.run(process_pipeline_async(project_id, generation_mode, file_paths, db))

        # Store Final Blueprint
        project.enterprise_blueprint = blueprint_dump
        project.status = "completed"
        db.commit()
        
        # Notify clients after the database transaction has successfully committed
        update_progress(project_id, "Completed", 100)
        
        return "Success"
    except Exception as e:
        db.rollback()
        project = db.query(Project).filter(Project.id == project_id).first()
        if project:
            project.status = "failed"
            db.commit()
        logger.error(f"Task failed: {e}", exc_info=True)
        update_progress(project_id, "Completed", 100, error=str(e))
        return str(e)
    finally:
        db.close()
