from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

# --- Shared Base Models ---
class ScoredEntity(BaseModel):
    name: str = Field(..., description="Entity name or identifier")
    confidence_score: float = Field(..., description="Confidence score between 0.0 and 1.0", ge=0.0, le=1.0)
    reasoning_notes: str = Field(..., description="Explanation of why this entity was inferred")

class ObservabilityContext(BaseModel):
    logs: List[Dict[str, Any]] = Field(default=[])
    total_gemini_calls: int = 0
    total_tokens_used: int = 0
    estimated_cost_usd: float = 0.0
    stages_skipped: int = 0
    generation_mode: str = "Standard"

# --- 0. Pre-Flight Classification ---
class AppClassification(BaseModel):
    primary_category: str = Field(..., description="e.g. Login/Auth, Dashboard, Ecommerce, CRM, Admin Panel")
    layout_style: str = Field(..., description="e.g. Form, Grid, Table, Wizard")
    detected_screens: int

# --- 1. Unified Product Context (Stage 1) ---
class UIComponent(ScoredEntity):
    component_type: str
    layout_hierarchy_level: int

class BusinessFeature(ScoredEntity):
    description: str

class DomainEntity(ScoredEntity):
    attributes: List[str]
    relationships: List[str]

class BAUserStory(BaseModel):
    story_name: str = Field(..., description="A short descriptive title for this user story")
    persona: str = Field(..., description="The user persona for this story")
    story_statement: str = Field(..., description="Agile story statement: As a [persona], I want to [action], so that [value]")
    business_rules: List[str] = Field(..., description="Specific business logic rules, constraints, and edge cases derived from the design")
    acceptance_criteria: List[str] = Field(..., description="Acceptance criteria in BDD format (Given, When, Then)")
    out_of_scope: List[str] = Field(default=[], description="What is specifically not included in this feature")

class UnifiedProductContext(BaseModel):
    classification: Optional[AppClassification] = None
    ui_components: List[UIComponent] = Field(default=[])
    semantic_features: List[BusinessFeature] = Field(default=[])
    inferred_personas: List[ScoredEntity] = Field(default=[])
    domain_entities: List[DomainEntity] = Field(default=[])
    business_capabilities: List[str] = Field(default=[])
    product_summary: str = ""
    initial_complexity_signals: List[str] = Field(default=[])
    ba_user_stories: List[BAUserStory] = Field(default=[])

# --- 2. Solution Sizing Context (Deterministic Stage 2) ---
class FeatureComplexity(BaseModel):
    feature_name: str
    complexity_score: int
    reasoning: str

class SolutionSizingContext(BaseModel):
    product_scale: str = Field(..., description="e.g. 'mvp', 'startup', 'mid_scale', 'enterprise', 'global_platform'")
    architecture_recommendation: str = Field(..., description="e.g. 'modular_monolith', 'service_oriented', 'microservices'")
    architecture_reasoning: str
    estimated_engineers_min: int
    estimated_engineers_max: int
    estimated_sprints_min: int
    estimated_sprints_max: int
    infra_complexity: str = Field(..., description="'low', 'medium', 'high'")
    operational_complexity: str = Field(..., description="'low', 'medium', 'high'")
    recommended_stack: List[str]
    confidence_score: float
    future_scaling_path: str
    reasoning_summary: str
    feature_complexity_breakdown: List[FeatureComplexity] = Field(default=[])

# --- 3. System Design Context (Stage 3) ---
class WorkflowState(BaseModel):
    state_name: str
    transitions_to: List[str]
    trigger: str

class ArchitectureNode(ScoredEntity):
    node_type: str = Field(..., description="e.g., 'Microservice', 'Database', 'Message Queue', 'API Gateway'")
    technology_recommendation: str = Field(..., description="e.g., 'PostgreSQL', 'Kafka', 'FastAPI'")

class DBTable(BaseModel):
    table_name: str
    columns: List[str]
    relationships: List[str]

class APIEndpoint(BaseModel):
    method: str
    path: str
    description: str

class RolePermission(BaseModel):
    role: str
    permissions: List[str]

class SystemDesignContext(BaseModel):
    workflows: List[WorkflowState] = Field(default=[])
    architecture_pattern: str = ""
    architecture_nodes: List[ArchitectureNode] = Field(default=[])
    service_relationships: List[str] = Field(default=[])
    db_schema: List[DBTable] = Field(default=[])
    api_contracts: List[APIEndpoint] = Field(default=[])
    rbac_roles: List[RolePermission] = Field(default=[])
    deployment_strategy: str = ""

# --- 4. Delivery Planning Context (Stage 4) ---
class DevOpsTask(BaseModel):
    task: str
    infrastructure_impact: str

class AgileStory(BaseModel):
    id: str
    title: str
    business_goal: str
    technical_description: str
    acceptance_criteria: List[str]
    frontend_tasks: List[str]
    backend_tasks: List[str]
    database_tasks: List[str]
    qa_tasks: List[str]
    story_points: int
    priority: str
    estimated_sprint: int
    risk_score: float
    owner_team: str

class TechnicalRisk(ScoredEntity):
    mitigation_strategy: str

class DeliveryPlanningContext(BaseModel):
    epics: List[str] = Field(default=[])
    stories: List[AgileStory] = Field(default=[])
    devops_tasks: List[DevOpsTask] = Field(default=[])
    dependency_graph: List[str] = Field(default=[])
    risks_analysis: List[TechnicalRisk] = Field(default=[])
    jira_payload: Optional[Dict[str, Any]] = None

# --- 5. Final Validation Context (Stage 5) ---
class FinalValidationContext(BaseModel):
    original_architecture: Optional[str] = None
    corrected_architecture: Optional[str] = None
    nodes_pruned: List[str] = Field(default=[], description="List of nodes removed due to low confidence")
    validation_reasoning: str = ""
    overengineering_score: int = 0
    final_confidence: float = 1.0

# --- Project Context (Master Memory Object) ---
class ProjectContext(BaseModel):
    project_id: str
    generation_mode: str = "Standard"
    unified_product: Optional[UnifiedProductContext] = None
    solution_sizing: Optional[SolutionSizingContext] = None
    system_design: Optional[SystemDesignContext] = None
    delivery_planning: Optional[DeliveryPlanningContext] = None
    final_validation: Optional[FinalValidationContext] = None
    observability: ObservabilityContext = Field(default_factory=ObservabilityContext)

# --- Final Enterprise Blueprint ---
class EnterpriseBlueprint(BaseModel):
    project_id: str
    summary: str
    unified_product: Optional[UnifiedProductContext]
    solution_sizing: Optional[SolutionSizingContext]
    system_design: Optional[SystemDesignContext]
    delivery_planning: Optional[DeliveryPlanningContext]
    final_validation: Optional[FinalValidationContext]
    observability: ObservabilityContext
