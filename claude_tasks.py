"""Runs Claude Code headlessly and tracks each run as a task."""
import asyncio
import json
import os
import signal
import uuid
from dataclasses import dataclass, field

from mcp.server.mcpserver.exceptions import ToolError

from claude_sessions import CLAUDE_BIN

STREAM_LINE_LIMIT_BYTES = 64 * 1024 * 1024
MAX_RUNNING_TASKS = 3
RECENT_ACTIVITY_COUNT = 8
ACTIVITY_PREVIEW_CHARS = 300
STDERR_TAIL_CHARS = 1000

BRIDGE_INSTRUCTIONS = (
    "This request came from the user's phone through the Muse assistant, and your final reply is "
    "sent to Meta's cloud. Keep the reply short and plain. Never put passwords, API keys, tokens, "
    "private keys or customers' personal data in it; say where the value lives on this machine "
    "instead. Nobody can answer a prompt mid-run: before anything irreversible, outward-facing or "
    "affecting production that the request does not name explicitly, stop and ask in your reply."
)


@dataclass
class ClaudeTask:
    task_id: str
    cwd: str
    process: asyncio.subprocess.Process
    session_id: str | None = None
    status: str = "running"
    result: str | None = None
    activity: list[str] = field(default_factory=list)
    finished: asyncio.Event = field(default_factory=asyncio.Event)
    watcher: asyncio.Task | None = None

    def snapshot(self) -> dict:
        return {
            "task_id": self.task_id,
            "status": self.status,
            "session_id": self.session_id,
            "cwd": self.cwd,
            "recent_activity": self.activity[-RECENT_ACTIVITY_COUNT:],
            "result": self.result,
        }


class ClaudeTaskRunner:
    def __init__(self) -> None:
        self._tasks: dict[str, ClaudeTask] = {}

    async def start(
        self, prompt: str, cwd: str, resume_session_id: str | None, fork: bool
    ) -> ClaudeTask:
        running = [task for task in self._tasks.values() if task.status == "running"]
        if len(running) >= MAX_RUNNING_TASKS:
            raise ToolError(f"{MAX_RUNNING_TASKS} tasks are already running; wait or stop one.")
        if resume_session_id and any(task.session_id == resume_session_id for task in running):
            raise ToolError("A task is already running in that session; wait for it to finish.")

        process = await asyncio.create_subprocess_exec(
            *_build_command(resume_session_id, fork),
            cwd=cwd,
            env=_clean_environment(),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            limit=STREAM_LINE_LIMIT_BYTES,
            start_new_session=True,
        )
        task = ClaudeTask(task_id=uuid.uuid4().hex[:8], cwd=cwd, process=process)
        if resume_session_id and not fork:
            task.session_id = resume_session_id
        self._tasks[task.task_id] = task
        task.watcher = asyncio.create_task(self._watch(task, prompt))
        return task

    def get(self, task_id: str) -> ClaudeTask:
        if task_id not in self._tasks:
            raise ToolError(f"No task {task_id}. Tasks are forgotten when the bridge restarts.")
        return self._tasks[task_id]

    async def wait(self, task: ClaudeTask, seconds: float) -> None:
        try:
            await asyncio.wait_for(task.finished.wait(), timeout=seconds)
        except asyncio.TimeoutError:
            pass

    async def stop(self, task: ClaudeTask) -> None:
        if task.status != "running":
            return
        task.status = "stopped"
        os.killpg(task.process.pid, signal.SIGTERM)
        await task.finished.wait()

    async def _watch(self, task: ClaudeTask, prompt: str) -> None:
        stderr_reader = asyncio.create_task(task.process.stderr.read())
        try:
            task.process.stdin.write(prompt.encode())
            task.process.stdin.close()
            async for line in task.process.stdout:
                _apply_event(task, line)
            await task.process.wait()
            stderr = (await stderr_reader).decode(errors="replace")
            if task.status == "running":
                task.status = "failed"
                task.result = f"Claude exited early. {stderr[-STDERR_TAIL_CHARS:]}"
        except Exception as error:
            task.status = "failed"
            task.result = f"The bridge lost track of this run: {error}"
        finally:
            task.finished.set()


def _build_command(resume_session_id: str | None, fork: bool) -> list[str]:
    command = [
        CLAUDE_BIN, "--print", "--verbose",
        "--output-format", "stream-json",
        "--permission-mode", "auto",
        "--permission-prompts", "none",
        "--append-system-prompt", BRIDGE_INSTRUCTIONS,
    ]
    if resume_session_id:
        command += ["--resume", resume_session_id]
    if fork:
        command.append("--fork-session")
    return command


def _clean_environment() -> dict[str, str]:
    # Inherited CLAUDE* variables would make the run think it is nested in another session.
    return {key: value for key, value in os.environ.items() if not key.startswith("CLAUDE")}


def _apply_event(task: ClaudeTask, line: bytes) -> None:
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        return
    task.session_id = event.get("session_id") or task.session_id
    if event.get("type") == "assistant":
        task.activity += _describe_activity(event)
    elif event.get("type") == "result" and task.status == "running":
        task.status = "failed" if event.get("is_error") else "done"
        task.result = event.get("result") or event.get("subtype")


def _describe_activity(event: dict) -> list[str]:
    descriptions = []
    for block in event["message"]["content"]:
        if block["type"] == "text":
            descriptions.append(block["text"][:ACTIVITY_PREVIEW_CHARS])
        elif block["type"] == "tool_use":
            detail = block["input"].get("description") or block["input"].get("file_path") or ""
            descriptions.append(f"[{block['name']}] {detail}"[:ACTIVITY_PREVIEW_CHARS])
    return descriptions
