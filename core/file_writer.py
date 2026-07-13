from pathlib import Path
from datetime import datetime


def safe_name(name: str) -> str:
    clean = ''.join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in name).strip()
    return clean.replace(' ', '_') or 'Untitled_Project'


def write_text(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + '\n', encoding='utf-8')
    return path


def append_log(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with path.open('a', encoding='utf-8') as f:
        f.write(f'\n[{stamp}] {content}\n')
    return path
