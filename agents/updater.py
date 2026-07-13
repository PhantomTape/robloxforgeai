from pathlib import Path
from datetime import datetime
from core.file_writer import write_text
from core.ai_provider import AIProvider
from core.context import read_project_context

class UpdateAgent:
    name = 'Update Agent'

    def run(self, project: Path, idea: str = '') -> Path:
        stamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        context = read_project_context(project)
        prompt = f"""Create the next Roblox update plan.
Focus: {idea or 'improve weakest area'}

Project context:
{context}

Include new content, scripts to add, UI improvements, balance changes, bug fixes, Studio placement notes, testing checklist, and patch notes."""
        content = AIProvider().complete('content', prompt, system='You plan Roblox live-service updates.')
        return write_text(project / 'updates' / f'update_{stamp}.md', f'# Update Plan {stamp}\n\n' + content)
