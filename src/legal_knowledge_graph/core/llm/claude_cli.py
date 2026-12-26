"""
Gọi Claude qua CLI `claude` đã cài và đăng nhập sẵn trên máy (không cần API key).

Tự tìm CLI theo thứ tự: LKG_CLAUDE_CLI -> PATH -> các chỗ cài thường gặp (bản
native, npm, Homebrew) -> bản đi kèm extension Claude Code của VS Code.

Mỗi lời gọi là một tiến trình `claude -p` độc lập, chạy ở thư mục tạm rỗng và
tắt hết công cụ, hook, MCP, CLAUDE.md: CLI chỉ sinh chữ, không đọc hay sửa gì
trên máy. Prompt đi qua stdin và file vì dòng lệnh Windows giới hạn 32k ký tự.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

from .. import config
from ..observability import turn_deadline

# Biến của phiên Claude Code đang mở (nếu server được chạy từ trong phiên đó):
# để lại thì tiến trình con tưởng mình là phiên con. Biến đăng nhập giữ nguyên.
_SESSION_ENV = re.compile(
    r"^(CLAUDECODE|CLAUDE_PID|CLAUDE_EFFORT|CLAUDE_AGENT_SDK_VERSION"
    r"|CLAUDE_CODE_(SESSION|CHILD|ENTRYPOINT|EXECPATH|MESSAGING|HOST|STARTER|ENABLE|EMIT|STARTUP|QUESTION).*)$")


class ClaudeCliError(Exception):
    pass


def _version_key(path: Path) -> tuple[int, ...]:
    match = re.search(r"claude-code-(\d+)\.(\d+)\.(\d+)", str(path))
    return tuple(int(x) for x in match.groups()) if match else (0,)


def _unwrap_npm_shim(path: Path) -> list[str] | None:
    """`claude.cmd` của npm đi qua cmd.exe, làm hỏng dấu nháy của --json-schema:
    gọi thẳng chương trình thật nằm trong gói npm. None nếu không tìm ra."""

    package = path.parent / "node_modules" / "@anthropic-ai" / "claude-code"
    for name in ("bin/claude.exe", "claude.exe"):
        if (package / name).is_file():
            return [str(package / name)]
    node = shutil.which("node")
    if node and (package / "cli.js").is_file():
        return [node, str(package / "cli.js")]
    return None


def _candidates() -> list[Path]:
    home = Path.home()
    exe = "claude.exe" if os.name == "nt" else "claude"
    paths = [Path(p) for p in (shutil.which("claude"),) if p]
    paths += [home / ".local" / "bin" / exe, home / ".claude" / "local" / exe]
    if os.name == "nt":
        if os.getenv("APPDATA"):
            paths.append(Path(os.environ["APPDATA"]) / "npm" / "claude.cmd")
    else:
        paths += [home / ".npm-global" / "bin" / exe, Path("/opt/homebrew/bin/claude"), Path("/usr/local/bin/claude")]
    for editor in (".vscode", ".vscode-insiders", ".cursor", ".windsurf"):
        bundled = (home / editor / "extensions").glob(f"anthropic.claude-code-*/resources/native-binary/{exe}")
        paths += sorted(bundled, key=_version_key, reverse=True)
    return paths


@lru_cache(maxsize=1)
def find_cli() -> tuple[str, ...]:
    """Lệnh chạy được CLI. Không thấy -> ClaudeCliError nói rõ cách khắc phục."""

    if config.CLAUDE_CLI:
        path = Path(config.CLAUDE_CLI).expanduser()
        if not path.is_file():
            raise ClaudeCliError(f"LKG_CLAUDE_CLI trỏ tới file không tồn tại: {path}")
        candidates = [path]
    else:
        candidates = _candidates()
    for path in candidates:
        if not path.is_file():
            continue
        if os.name == "nt" and path.suffix.lower() != ".exe":
            command = _unwrap_npm_shim(path)
            if command:
                return tuple(command)
            continue
        return (str(path),)
    raise ClaudeCliError(
        "Không tìm thấy CLI `claude` trên máy này. Cài Claude Code (https://claude.com/claude-code), chạy `claude` "
        "một lần để đăng nhập rồi mở lại server. Cài ở chỗ khác thì đặt LKG_CLAUDE_CLI. "
        "Muốn dùng Gemini thì đặt LKG_LLM_PROVIDER=gemini trong .env."
    )


def _timeout() -> float:
    timeout = config.CLAUDE_TIMEOUT_SECONDS
    deadline = turn_deadline()
    if deadline is not None:
        timeout = min(timeout, deadline - time.time())
    if timeout <= 0:
        raise ClaudeCliError("Hết thời gian của lượt hỏi trước khi gọi được Claude")
    return timeout


def run(system: str, prompt: str, *, model: str, effort: str, schema: dict | None = None) -> dict[str, Any]:
    """Một lượt hỏi. Trả nguyên JSON kết quả của CLI: `result` là chữ,
    `structured_output` là object khi có `schema`."""

    command = [*find_cli(), "-p", "--model", model, "--effort", effort, "--output-format", "json", "--tools", "",
               "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"]
    if schema is not None:
        command += ["--json-schema", json.dumps(schema, ensure_ascii=False)]
    env = {k: v for k, v in os.environ.items() if not _SESSION_ENV.match(k)}
    timeout = _timeout()

    with tempfile.TemporaryDirectory(prefix="lkg-claude-", ignore_cleanup_errors=True) as cwd:
        system_file = Path(cwd) / "system.txt"
        system_file.write_text(system or "Bạn là trợ lý trả lời ngắn gọn bằng tiếng Việt.", encoding="utf-8")
        command += ["--system-prompt-file", str(system_file)]
        try:
            proc = subprocess.run(command, input=prompt.encode("utf-8", "replace"), cwd=cwd, env=env,
                                  capture_output=True, timeout=timeout,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired as exc:
            raise ClaudeCliError(f"Claude CLI không trả lời trong {timeout:.0f} giây") from exc
        except OSError as exc:
            raise ClaudeCliError(f"Không chạy được Claude CLI ({command[0]}): {exc}") from exc
    stdout, stderr = (raw.decode("utf-8", "replace") for raw in (proc.stdout, proc.stderr))
    return _parse(stdout, stderr, proc.returncode, wants_schema=schema is not None)


def _parse(stdout: str, stderr: str, returncode: int, *, wants_schema: bool) -> dict[str, Any]:
    reply = None
    for line in reversed(stdout.splitlines()):
        if line.startswith("{"):
            try:
                reply = json.loads(line)
            except ValueError:
                continue
            break
    if not isinstance(reply, dict):
        raise ClaudeCliError(f"Claude CLI thoát mã {returncode}: {(stderr or stdout).strip()[-400:] or 'không có đầu ra'}")
    if reply.get("is_error") or returncode != 0:
        detail = str(reply.get("result") or reply.get("subtype") or stderr).strip()[:400]
        raise ClaudeCliError(f"Claude CLI báo lỗi: {detail} (chưa đăng nhập thì chạy `claude` một lần để đăng nhập)")
    if wants_schema and not isinstance(reply.get("structured_output"), dict):
        raise ClaudeCliError("Claude CLI không trả output đúng schema")
    return reply
