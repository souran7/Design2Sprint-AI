import logging
from app.schemas.enterprise_schema import ProjectContext, SolutionSizingContext, FeatureComplexity
from app.ai.providers.gemini_provider import GeminiProvider
from app.services.complexity_scoring_engine import ComplexityScoringEngine

logger = logging.getLogger(__name__)

class SolutionSizingService:
    def __init__(self, provider: GeminiProvider):
        self.provider = provider

    async def determine_scale(self, context: ProjectContext) -> SolutionSizingContext:
        """
        Determines the appropriate product scale and architecture based on deterministic complexity scoring.
        """
        logger.info("Starting Solution Sizing Analysis...")
        
        # 1. Run Deterministic Scoring
        scoring_data = ComplexityScoringEngine.calculate_score(context)
        feature_breakdown = [f.model_dump() for f in scoring_data["feature_breakdown"]]
        
        domain_data = context.unified_product.model_dump_json() if context.unified_product else ""
        semantic_data = ""
        
        prompt = f"""
        You are an elite, pragmatic Staff+ Solution Architect.
        
        BUSINESS CONTEXT:
        {semantic_data}
        
        DOMAIN ENTITIES:
        {domain_data}
        
        DETERMINISTIC SCORING RESULTS (STRICT ENFORCEMENT):
        - Calculated Product Scale: {scoring_data["product_scale"]}
        - Target Architecture: {scoring_data["architecture_recommendation"]}
        - Sprints: {scoring_data["sprint_min"]} to {scoring_data["sprint_max"]}
        - Team Size: {scoring_data["team_min"]} to {scoring_data["team_max"]}
        - Infra Complexity: {scoring_data["infra_complexity"]}
        - Detected Feature Complexity Breakdown: {feature_breakdown}
        
        TASK:
        1. Synthesize these deterministic bounds into a coherent Solution Sizing Context.
        2. DO NOT deviate from the strict numerical bounds for sprints and team sizes.
        3. Explain WHY this architecture and team size is recommended (Architecture Reasoning).
        4. Recommend a technology stack that is perfectly proportional to the product scale (e.g., FastAPI/Postgres for MVP, Kubernetes/Kafka ONLY for Enterprise).
        5. Define a pragmatic future scaling path.
        """
        
        sizing_context = await self.provider.generate_pydantic_async(
            prompt=prompt,
            schema=SolutionSizingContext,
            context=context,
            stage_name="Solution Sizing",
            retries=2
        )

        if not sizing_context:
            logger.warning("Solution Sizing failed. Falling back to deterministic bounds.")
            
            fb = [FeatureComplexity(**f) for f in feature_breakdown]
            
            return SolutionSizingContext(
                product_scale=scoring_data["product_scale"],
                architecture_recommendation=scoring_data["architecture_recommendation"],
                architecture_reasoning="Calculated deterministically via fallback.",
                estimated_engineers_min=scoring_data["team_min"],
                estimated_engineers_max=scoring_data["team_max"],
                estimated_sprints_min=scoring_data["sprint_min"],
                estimated_sprints_max=scoring_data["sprint_max"],
                infra_complexity=scoring_data["infra_complexity"],
                operational_complexity=scoring_data["infra_complexity"],
                recommended_stack=["FastAPI", "PostgreSQL", "Redis", "Next.js"],
                confidence_score=0.8,
                future_scaling_path="Migrate to distributed services when traffic requires.",
                reasoning_summary="Auto-generated due to AI generation failure.",
                feature_complexity_breakdown=fb
            )
            
        return sizing_context
