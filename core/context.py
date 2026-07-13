from pathlib import Path

MAX_FILE_CHARS = 3500


def read_project_context(project: Path, max_chars: int = 12000) -> str:
    parts = []
    for item in ["PROJECT.md", "docs", "terrain", "ui", "scripts", "reports", "updates"]:
        path = project / item
        files = [path] if path.is_file() else sorted([p for p in path.rglob("*") if p.is_file()]) if path.is_dir() else []
        for f in files:
            if f.suffix.lower() not in {".md", ".lua", ".json", ".txt"}:
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")[:MAX_FILE_CHARS]
            except Exception:
                continue
            parts.append(f"\n--- FILE: {f.relative_to(project)} ---\n{text}")
            if sum(len(x) for x in parts) > max_chars:
                return "".join(parts)[:max_chars]
    return "".join(parts)[:max_chars]
