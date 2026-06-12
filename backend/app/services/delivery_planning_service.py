import os
from typing import Dict, Any
from app.schemas.enterprise_schema import ProjectContext, DeliveryPlanningContext
from app.ai.providers.gemini_provider import GeminiProvider
from app.services.observability_service import ObservabilityService

class DeliveryPlanningService:
    def __init__(self, provider: GeminiProvider):
        self.provider = provider

    def _read_prompt(self, filename: str) -> str:
        try:
            path = os.path.join(os.getcwd(), "app", "prompts", "shared", filename)
            with open(path, "r") as f:
                return f.read()
        except:
            return ""

    async def plan_delivery(self, context: ProjectContext) -> DeliveryPlanningContext:
        mode = context.generation_mode
        if mode == "Quick":
            prompt_depth = "Generate ONLY basic implementation stories. Skip devops and deep dependency graphs."
        else:
            prompt_depth = "Generate a comprehensive Jira backlog including DevOps, QA, and dependencies."

        jira_rules = self._read_prompt("jira_rules.md")
        
        arch_summary = "Unknown Architecture"
        if context.system_design:
            arch_summary = f"Pattern: {context.system_design.architecture_pattern}\nNodes: {[n.name for n in context.system_design.architecture_nodes]}"

        prompt = f"""
        You are a Staff Technical Program Manager and Agile Coach.
        Create an implementation backlog for this architecture:
        {arch_summary}
        
        {jira_rules}
        
        {prompt_depth}
        """
        
        result = await self.provider.generate_pydantic_async(
            prompt=prompt,
            schema=DeliveryPlanningContext,
            context=context,
            stage_name="Delivery Planning",
            retries=3
        )
        
        if not result:
            raise Exception("Failed to generate Delivery Planning from Gemini.")
            
        # Auto-generate the Jira Payload from the stories
        if result.stories:
            jira_issues = []
            for story in result.stories:
                jira_issues.append({
                    "fields": {
                        "project": {"key": "PRJ"},
                        "summary": story.title,
                        "description": f"{story.technical_description}\n\nAcceptance Criteria:\n" + "\n".join(story.acceptance_criteria),
                        "issuetype": {"name": "Story"},
                        "customfield_10016": story.story_points
                    }
                })
            result.jira_payload = {"issues": jira_issues}
            
        return result
