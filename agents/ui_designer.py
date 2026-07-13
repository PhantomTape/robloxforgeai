from pathlib import Path
from core.file_writer import write_text
from core.ai_provider import AIProvider

class UIDesignerAgent:
    name = 'UIDesignerAgent'
    def run(self, project: Path, idea: str) -> Path:
        prompt = f"""Create a Roblox UI plan including HUD, shop, inventory, quest tracker, pet UI, teleport menu, RemoteEvents, and LocalScript placement.

Game idea:
{idea}

Use practical Roblox Studio implementation notes."""
        content = AIProvider().complete('ui', prompt, system='You are an expert Roblox development agent.')
        target = 'ui'
        filename = 'ui_design_plan.md'
        return write_text(project / target / filename, '# UI Design Plan\n\n' + content)
