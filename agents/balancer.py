from pathlib import Path
from core.file_writer import write_text
from core.ai_provider import AIProvider
from core.context import read_project_context

class BalancerAgent:
    name = 'Balancing Agent'

    def run(self, project: Path, idea: str = '') -> Path:
        context = read_project_context(project)
        prompt = f"""Review this Roblox project and create a balance report.
Idea: {idea}

Project context:
{context}

Include starter values, formulas, economy pacing, egg rarity rates, quest rewards, boss stats, anti-pay-to-win warnings, and retention hooks."""
        content = AIProvider().complete('balance', prompt, system='You are a Roblox economy balancer.')
        return write_text(project / 'reports' / 'balance_report.md', '# Balance Report\n\n' + content)
