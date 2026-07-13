from pathlib import Path
from core.file_writer import write_text
from core.ai_provider import AIProvider

class GameDirectorAgent:
    name = 'GameDirectorAgent'
    def run(self, project: Path, idea: str) -> Path:
        prompt = f"""Create a detailed Roblox game design blueprint including hook, core loop, currencies, progression, zones, NPCs, quests, monetization, MVP, and roadmap.

Game idea:
{idea}

Use practical Roblox Studio implementation notes."""
        content = AIProvider().complete('director', prompt, system='You are an expert Roblox development agent.')
        target = 'docs'
        filename = 'game_design_blueprint.md'
        return write_text(project / target / filename, '# Game Design Blueprint\n\n' + content)
