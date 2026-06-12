import logging
from typing import Dict, List, Any
from app.schemas.enterprise_schema import ProjectContext, FeatureComplexity

logger = logging.getLogger(__name__)

class ComplexityScoringEngine:
    # Baseline Feature Weights
    WEIGHTS = {
        # Authentication
        "Email Login": 1,
        "Signup": 1,
        "Password Reset": 1,
        "Social Login": 2,
        "MFA": 3,
        "2FA": 3,
        "RBAC": 4,
        "Role-Based Access": 4,
        "Permissions": 3,
        
        # Platform Features
        "Dashboard": 2,
        "Admin Panel": 4,
        "Analytics": 5,
        "Billing": 5,
        "Payment": 5,
        "Realtime Collaboration": 6,
        "Realtime Sync": 6,
        "Workflow Automation": 6,
        "Workflow Engine": 6,
        "AI Features": 7,
        "Machine Learning": 7,
        "Multi-tenancy": 7,
        "Multi-tenant": 7,
        
        # Infrastructure
        "Queue System": 4,
        "Background Jobs": 3,
        "Event Streaming": 6,
        "Kafka": 6,
        "Distributed Services": 7,
        "Microservices": 7
    }

    @staticmethod
    def calculate_score(context: ProjectContext) -> Dict[str, Any]:
        """
        Calculates deterministic scoring and caps based on inferred features.
        """
        logger.info("Running Deterministic Complexity Scoring Engine...")
        
        detected_features = []
        total_score = 0
        
        # We will scan unified product context for keywords
        search_text = ""
        up = context.unified_product
        if up:
            if up.semantic_features:
                search_text += " ".join([f.name + " " + getattr(f, 'description', getattr(f, 'reasoning_notes', '')) for f in up.semantic_features])
            if up.inferred_personas:
                search_text += " ".join([p.name for p in up.inferred_personas])
            if up.domain_entities:
                search_text += " ".join([e.name + " " + " ".join(e.attributes) for e in up.domain_entities])
            if up.business_capabilities:
                search_text += " ".join(up.business_capabilities)

        search_text = search_text.lower()
        
        feature_breakdown = []
        
        for feature_name, score in ComplexityScoringEngine.WEIGHTS.items():
            if feature_name.lower() in search_text:
                # To avoid duplicate counting of MFA/2FA, etc.
                if feature_name == "MFA" and "2FA" in [f.feature_name for f in feature_breakdown]:
                    continue
                if feature_name == "Realtime Sync" and "Realtime Collaboration" in [f.feature_name for f in feature_breakdown]:
                    continue

                total_score += score
                feature_breakdown.append(FeatureComplexity(
                    feature_name=feature_name,
                    complexity_score=score,
                    reasoning=f"Detected '{feature_name.lower()}' in project context."
                ))
                detected_features.append(feature_name)

        # Baseline Rules
        if total_score <= 8:
            architecture = "modular_monolith"
            team_min, team_max = 1, 3
            sprint_min, sprint_max = 1, 2
            infra_complexity = "low"
            product_scale = "mvp"
        elif total_score <= 18:
            architecture = "service_oriented"
            team_min, team_max = 3, 6
            sprint_min, sprint_max = 3, 6
            infra_complexity = "medium"
            product_scale = "startup"
        else:
            architecture = "microservices"
            team_min, team_max = 6, 15
            sprint_min, sprint_max = 6, 20
            infra_complexity = "high"
            product_scale = "enterprise"

        # Apply Hard Caps & Overrides
        enterprise_indicators = ["Multi-tenancy", "Multi-tenant", "Analytics", "Billing", "Workflow Automation", "Realtime Sync", "Distributed Services", "Event Streaming", "AI Features"]
        has_enterprise_indicator = any(ind in detected_features for ind in enterprise_indicators)

        if not has_enterprise_indicator:
            # Cap at startup scale if no enterprise indicators
            if sprint_max > 5:
                sprint_max = 5
                sprint_min = min(sprint_min, 4)
            if team_max > 6:
                team_max = 6
                team_min = min(team_min, 4)
            if architecture == "microservices":
                architecture = "service_oriented"
            if product_scale == "enterprise":
                product_scale = "mid_scale"

        return {
            "total_score": total_score,
            "architecture_recommendation": architecture,
            "team_min": team_min,
            "team_max": team_max,
            "sprint_min": sprint_min,
            "sprint_max": sprint_max,
            "infra_complexity": infra_complexity,
            "product_scale": product_scale,
            "feature_breakdown": feature_breakdown
        }
