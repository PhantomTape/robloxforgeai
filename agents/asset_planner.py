from pathlib import Path
from core.file_writer import write_text
from core.ai_provider import AIProvider

class AssetPlannerAgent:
    name = 'AssetPlannerAgent'
    def run(self, project: Path, idea: str) -> Path:
        prompt = f"""Make an asset production list for models, props, NPCs, UI icons, VFX, sounds, badges, thumbnails, and simple Roblox part builds.

Game idea:
{idea}

Use practical Roblox Studio implementation notes."""
        content = AIProvider().complete('content', prompt, system='You are an expert Roblox development agent.')
        target = 'assets'
        filename = 'asset_plan.md'
        return write_text(project / target / filename, '# Asset Plan\n\n' + content)
