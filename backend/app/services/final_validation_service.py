import time
from app.schemas.enterprise_schema import ProjectContext, FinalValidationContext
from app.services.observability_service import ObservabilityService

class FinalValidationService:
    def __init__(self):
        pass

    def validate_and_prune(self, context: ProjectContext) -> FinalValidationContext:
        start_time = ObservabilityService.track_stage_start("Final Validation & Pruning")
        
        validation = FinalValidationContext(
            original_architecture=context.system_design.architecture_pattern if context.system_design else "Unknown",
            nodes_pruned=[],
            overengineering_score=0,
            final_confidence=1.0,
            validation_reasoning="Architecture successfully validated."
        )
        
        if not context.system_design or not context.solution_sizing:
            ObservabilityService.track_stage_end(context, "Final Validation & Pruning", start_time, "python-logic", 0)
            return validation
            
        scale = context.solution_sizing.product_scale.lower()
        is_small_scale = scale in ["mvp", "startup"]
        
        pruned_nodes = []
        valid_nodes = []
        
        # Confidence-Weighted Suppression Thresholds
        min_confidence = 0.8 if is_small_scale else 0.5
        
        # Danger words that imply overengineering for small projects
        overengineering_flags = ["kafka", "kubernetes", "k8s", "microservices", "event bus", "cassandra", "hadoop"]
        
        for node in context.system_design.architecture_nodes:
            tech_lower = node.technology_recommendation.lower()
            type_lower = node.node_type.lower()
            
            is_overengineered = any(f in tech_lower or f in type_lower for f in overengineering_flags)
            
            # If it's a small project AND it recommends complex infra AND confidence is below threshold -> PRUNE
            if is_small_scale and is_overengineered and node.confidence_score < min_confidence:
                pruned_nodes.append(node.name)
                validation.overengineering_score += 10
            else:
                valid_nodes.append(node)
                
        # Update the context in-place to remove the hallucinations
        context.system_design.architecture_nodes = valid_nodes
        validation.nodes_pruned = pruned_nodes
        
        if pruned_nodes:
            validation.corrected_architecture = "Modular Monolith (Auto-Downsized)"
            if context.system_design.architecture_pattern == "Microservices":
                context.system_design.architecture_pattern = validation.corrected_architecture
                
            validation.validation_reasoning = f"Pruned hallucinated enterprise infrastructure ({', '.join(pruned_nodes)}) because the project scale is {scale} and confidence was below {min_confidence}."
            
        # Overall confidence score
        if len(valid_nodes) > 0:
            validation.final_confidence = sum(n.confidence_score for n in valid_nodes) / len(valid_nodes)
            
        ObservabilityService.track_stage_end(
            context, "Final Validation & Pruning", start_time, 
            "python-logic", 0, 0, 0, validation.final_confidence
        )
        
        return validation
