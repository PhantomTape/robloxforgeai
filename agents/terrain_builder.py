from pathlib import Path
from core.file_writer import write_text
from core.ai_provider import AIProvider

class TerrainBuilderAgent:
    name = 'TerrainBuilderAgent'
    def run(self, project: Path, idea: str) -> Path:
        prompt = f"""Design the Roblox world/map including spawn, zones, landmarks, NPC placement, boss arena, secrets, progression gates, and Studio checklist.

Game idea:
{idea}

Use practical Roblox Studio implementation notes."""
        content = AIProvider().complete('content', prompt, system='You are an expert Roblox development agent.')
        target = 'terrain'
        filename = 'world_terrain_plan.md'
        return write_text(project / target / filename, '# World & Terrain Plan\n\n' + content)
