"""Finds Claude Code sessions stored on, or running on, this machine."""
import json
import shutil
import subprocess
from pathlib import Path

CLAUDE_BIN = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
TRANSCRIPTS_DIR = Path.home() / ".claude/projects"
AGENTS_COMMAND_TIMEOUT_SECONDS = 20


def list_recent_sessions(limit: int) -> list[dict]:
    transcripts = sorted(
        TRANSCRIPTS_DIR.glob("*/*.jsonl"), key=lambda path: path.stat().st_mtime, reverse=True
    )
    live_ids = live_session_ids()
    return [
        {**_read_summary(path), "open_on_laptop": path.stem in live_ids}
        for path in transcripts[:limit]
    ]


def find_session(session_id: str) -> dict | None:
    for path in TRANSCRIPTS_DIR.glob("*/*.jsonl"):
        if path.stem == session_id:
            return _read_summary(path)
    return None


def live_session_ids() -> set[str]:
    result = subprocess.run(
        [CLAUDE_BIN, "agents", "--json"],
        capture_output=True, text=True, timeout=AGENTS_COMMAND_TIMEOUT_SECONDS, check=True,
    )
    return {agent["sessionId"] for agent in json.loads(result.stdout) if "sessionId" in agent}


def _read_summary(path: Path) -> dict:
    title, cwd = None, None
    with path.open(errors="replace") as transcript:
        for line in transcript:
            if '"aiTitle"' not in line and (cwd or '"cwd"' not in line):
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            title = entry.get("aiTitle") or title
            cwd = cwd or entry.get("cwd")
    return {"session_id": path.stem, "title": title, "cwd": cwd}
