import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models.database import Base

class Project(Base):
    __tablename__ = "projects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    status = Column(String, default="pending")  # pending, processing, completed, failed
    generation_mode = Column(String, default="Standard") # Quick, Standard, Enterprise
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Master Enterprise Architecture Payload
    enterprise_blueprint = Column(JSONB, nullable=True)
    
    design_files = relationship("DesignFile", back_populates="project")
    agile_artifacts = relationship("AgileArtifact", back_populates="project")

class DesignFile(Base):
    __tablename__ = "design_files"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"))
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    
    file_metadata = Column(JSONB, nullable=True) # Dimensions, chunk count, UI stats
    extracted_data = Column(JSONB, nullable=True) # Data from UI Analysis Pipeline
    
    project = relationship("Project", back_populates="design_files")

class AgileArtifact(Base):
    __tablename__ = "agile_artifacts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"))
    epic_name = Column(String, nullable=False)
    stories = Column(JSONB, nullable=False) # JSON containing stories, acceptance criteria, technical tasks
    
    project = relationship("Project", back_populates="agile_artifacts")
