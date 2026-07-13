from pathlib import Path
from core.file_writer import write_text
from core.ai_provider import AIProvider
from core.context import read_project_context

class BugHunterAgent:
    name = 'Bug Hunter Agent'

    def static_scan(self, project: Path) -> list[str]:
        issues = []
        for lua in project.glob('scripts/**/*.lua'):
            text = lua.read_text(encoding='utf-8', errors='ignore')
            rel = lua.relative_to(project)
            if 'DataStoreService' in text and 'pcall' not in text:
                issues.append(f'- {rel}: DataStore should use pcall.')
            if ('OnServerEvent' in text or 'OnServerInvoke' in text) and 'UserId' not in text and 'rate' not in text.lower():
                issues.append(f'- {rel}: Remote should validate/rate-limit.')
            if 'while true do' in text and 'task.wait' not in text:
                issues.append(f'- {rel}: Infinite loop risk.')
            if 'TODO' in text:
                issues.append(f'- {rel}: Contains TODO markers.')
        return issues

    def run(self, project: Path, idea: str = '') -> Path:
        static = self.static_scan(project)
        context = read_project_context(project)
        static_text = '\n'.join(static) if static else 'No static warnings.'
        prompt = f"""Review this Roblox project for bugs, exploit risks, missing systems, and Studio placement mistakes.

Static findings:
{static_text}

Project context:
{context}

Return critical issues and exact fixes."""
        ai = AIProvider().complete('bug', prompt, system='You are a strict Roblox Luau code reviewer.')
        content = '# Bug Hunter Report\n\n## Static Scan\n' + (static_text if static else '- No static warnings found.') + '\n\n## AI Review\n' + ai
        return write_text(project / 'reports' / 'bug_hunter_report.md', content)
