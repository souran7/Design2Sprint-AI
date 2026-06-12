from app.models.database import engine, Base
from app.models.models import Project, DesignFile, AgileArtifact
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def reset_database():
    """Drops all tables and recreates them with the latest schema."""
    logger.info("Dropping all existing database tables...")
    Base.metadata.drop_all(bind=engine)
    
    logger.info("Recreating database tables...")
    Base.metadata.create_all(bind=engine)
    
    logger.info("Database reset successfully completed.")

if __name__ == "__main__":
    reset_database()
