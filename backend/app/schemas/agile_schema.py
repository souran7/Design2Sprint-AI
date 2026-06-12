from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

# --- Foundational Models ---
class ScoredEntity(BaseModel):
    name: str = Field(..., description="The name of the entity or module")
    confidence: float = Field(..., description="Confidence score between 0.0 and 1.0")

class DependencyMap(BaseModel):
    source: str = Field(..., description="The dependent module/story")
    target: str = Field(..., description="The module/story it depends on")
    reason: str = Field(..., description="Why the dependency exists")

# --- Normalized Domain Model ---
class NormalizedDomainModel(BaseModel):
    product_type: str = Field(..., description="The inferred type of product (e.g., AI DevOps SaaS)")
    primary_personas: List[ScoredEntity] = Field(..., description="The detected user personas")
    modules: List[ScoredEntity] = Field(..., description="High-level feature modules detected")
    navigation: List[str] = Field(..., description="Main navigation structure")
    analytics_widgets: List[str] = Field(..., description="Detected analytics/charting components")
    workflows: List[str] = Field(..., description="Major functional workflows")
    security_features: List[str] = Field(..., description="Implied security measures (e.g., SSO, RBAC)")
    microservices: List[ScoredEntity] = Field(..., description="Inferred backend microservices")
    database_entities: List[ScoredEntity] = Field(..., description="Inferred relational or NoSQL database entities")
    integrations: List[str] = Field(..., description="Detected or implied third-party integrations")

# --- Architecture Complexity ---
class ComplexityMetrics(BaseModel):
    estimated_engineering_complexity: str = Field(..., description="Low, Medium, High, Extreme")
    recommended_team_size: int = Field(..., description="Estimated number of engineers required")
    estimated_sprints: int = Field(..., description="Estimated 2-week sprints to deliver MVP")
    risk_score: float = Field(..., description="Risk score 0.0 - 1.0")
    tech_stack: Dict[str, List[str]] = Field(..., description="Recommended stack (frontend, backend, infra, observability)")

# --- Agile Output ---
class StorySchema(BaseModel):
    id: str = Field(..., description="A unique identifier like STORY-1")
    title: str = Field(..., description="User story title in standard Agile format")
    target_persona: str = Field(..., description="The persona this story is written for (e.g., Developer, Admin)")
    description: str = Field(..., description="Detailed description of the user story")
    acceptance_criteria: List[str] = Field(..., description="Gherkin style (Given/When/Then) acceptance criteria")
    technical_tasks: List[str] = Field(..., description="Engineering tasks needed to complete the story")
    edge_cases: List[str] = Field(..., description="Potential edge cases and validation scenarios")

class AgileArtifactSchema(BaseModel):
    epic_name: str = Field(..., description="The overarching logical group for these stories")
    stories: List[StorySchema] = Field(..., description="List of structured user stories")
    dependency_graph: List[DependencyMap] = Field(..., description="How these stories relate to each other or external services")
    complexity: ComplexityMetrics = Field(..., description="Complexity overview for this Epic")
