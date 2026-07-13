from pathlib import Path
from datetime import datetime
from core.file_writer import write_text, safe_name
from core.ai_provider import AIProvider
from core.context import read_project_context

class ImproverAgent:
    name = 'Improver Agent'

    def run(self, project: Path, focus: str = 'find and build highest-impact missing Roblox system') -> Path:
        prompt = f"""Improve this Roblox project.
Focus: {focus}

Project context:
{read_project_context(project)}

Choose ONE missing system and write a complete Luau script. Output code only. Include placement comment. Use server-side validation."""
        code = AIProvider().complete('lua', prompt, system='You are a senior Roblox Luau engineer. Output code only.')
        code = code.replace('```lua', '').replace('```', '').strip()
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return write_text(project / 'scripts' / f'factory_{stamp}_{safe_name(focus[:45]).lower()}.server.lua', code)
