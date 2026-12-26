"""Provider CLI `claude`: tìm CLI, dựng lệnh, đọc kết quả. Dùng CLI giả là một
script Python nên không cần mạng hay tài khoản."""

import json
import os
import sys
import time

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from core import config
from core.chat import container
from core.chat.adapters import claude_cli_llm
from core.chat.adapters.claude_cli_llm import ClaudeCliLLM
from core.chat.models import RouterOutput
from core.llm import claude_cli

_FAKE = """
import json, os, sys, time
a = sys.argv[1:]
opt = lambda n: a[a.index(n) + 1] if n in a else None
seen = {"args": a, "prompt": sys.stdin.buffer.read().decode("utf-8"), "cwd": os.getcwd(),
        "system": open(opt("--system-prompt-file"), encoding="utf-8").read(),
        "env": [k for k in os.environ if k.startswith("CLAUDE")]}
open(os.environ["FAKE_SEEN"], "w", encoding="utf-8").write(json.dumps(seen))
time.sleep(float(os.environ.get("FAKE_SLEEP", "0")))
sys.stdout.buffer.write(os.environ["FAKE_REPLY"].encode("utf-8"))
"""


@pytest.fixture
def cli(monkeypatch, tmp_path):
    script, seen = tmp_path / "fake.py", tmp_path / "seen.json"
    script.write_text(_FAKE, encoding="utf-8")
    monkeypatch.setattr(claude_cli, "find_cli", lambda: (sys.executable, str(script)))
    monkeypatch.setenv("FAKE_SEEN", str(seen))

    def reply(**fields):
        monkeypatch.setenv("FAKE_REPLY", json.dumps({"type": "result", "is_error": False, **fields}))
        return lambda: json.loads(seen.read_text(encoding="utf-8"))

    return reply


def _llm():
    return ClaudeCliLLM("claude-sonnet-5-6", "medium")


def test_text_goes_through_stdin_with_everything_else_disabled(cli, monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "x")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "giữ lại")
    seen = cli(result=" Xin chào ")
    assert _llm().text([SystemMessage("Quy tắc"), HumanMessage("Học bổng?")], node="answer") == "Xin chào"
    got = seen()
    assert got["prompt"] == "Học bổng?" and got["system"] == "Quy tắc"
    args = got["args"]
    assert args[args.index("--model") + 1] == "claude-sonnet-5-6" and args[args.index("--effort") + 1] == "medium"
    assert args[args.index("--tools") + 1] == "" and "--safe-mode" in args
    assert "CLAUDECODE" not in got["env"] and "CLAUDE_CODE_SESSION_ID" not in got["env"]
    assert "CLAUDE_CODE_OAUTH_TOKEN" in got["env"]
    assert os.path.realpath(got["cwd"]) != os.path.realpath(os.getcwd())


def test_structured_output_is_validated(cli):
    fields = {k: None for k in RouterOutput.model_fields} | {"action": "search_articles", "phrase": "học bổng"}
    seen = cli(structured_output=fields)
    out = _llm().structured(RouterOutput, [HumanMessage("Học bổng?")], node="route")
    assert (out.action, out.phrase) == ("search_articles", "học bổng")
    args = seen()["args"]
    assert "phrase" in json.loads(args[args.index("--json-schema") + 1])["properties"]


@tool
def search_articles(query: str) -> str:
    """Tìm Điều."""
    return query


def test_tool_call_then_final_answer(cli):
    seen = cli(structured_output={"tool_calls": [{"name": "search_articles", "args": {"query": "học bổng"}}],
                                  "answer": ""})
    first = _llm().invoke_with_tools([SystemMessage("S"), HumanMessage("Hỏi")], [search_articles], node="agent")
    assert first.tool_calls[0]["name"] == "search_articles" and first.tool_calls[0]["args"] == {"query": "học bổng"}
    assert "### search_articles" in seen()["system"]

    seen = cli(structured_output={"tool_calls": [], "answer": "Theo Điều 5"})
    history = [SystemMessage("S"), HumanMessage("Hỏi"), first,
               ToolMessage("Điều 5 ...", tool_call_id=first.tool_calls[0]["id"], name="search_articles")]
    last = _llm().invoke_with_tools(history, [search_articles], node="agent")
    assert isinstance(last, AIMessage) and not last.tool_calls and last.content == "Theo Điều 5"
    prompt = seen()["prompt"]
    assert "[KẾT QUẢ CÔNG CỤ search_articles]\nĐiều 5" in prompt and "Gọi công cụ" in prompt


def test_errors_are_reported(cli, monkeypatch):
    cli(is_error=True, result="Not logged in")
    with pytest.raises(claude_cli.ClaudeCliError, match="Not logged in"):
        _llm().text([HumanMessage("a")], node="answer")
    monkeypatch.setenv("FAKE_REPLY", "không phải JSON")
    with pytest.raises(claude_cli.ClaudeCliError):
        _llm().text([HumanMessage("a")], node="answer")


def test_timeout_follows_turn_deadline(cli, monkeypatch):
    cli(result="muộn")
    monkeypatch.setenv("FAKE_SLEEP", "20")
    monkeypatch.setattr(claude_cli, "turn_deadline", lambda: time.time() + 1)
    started = time.time()
    with pytest.raises(claude_cli.ClaudeCliError, match="không trả lời"):
        _llm().text([HumanMessage("a")], node="answer")
    assert time.time() - started < 10


@pytest.fixture
def home(monkeypatch, tmp_path):
    """Máy trống: không có CLI trên PATH, thư mục home rỗng."""
    monkeypatch.setattr(config, "CLAUDE_CLI", "")
    monkeypatch.setattr(claude_cli.shutil, "which", lambda name: None)
    monkeypatch.setattr(claude_cli.Path, "home", lambda: tmp_path)
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))
    claude_cli.find_cli.cache_clear()
    yield tmp_path
    claude_cli.find_cli.cache_clear()


def _touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("")
    return path


_EXE = "claude.exe" if os.name == "nt" else "claude"


def test_find_cli_prefers_install_then_newest_editor_bundle(home):
    bundle = "resources/native-binary/" + _EXE
    _touch(home / ".vscode/extensions/anthropic.claude-code-2.1.99-x" / bundle)
    newest = _touch(home / ".vscode/extensions/anthropic.claude-code-2.1.358-x" / bundle)
    assert claude_cli.find_cli() == (str(newest),)
    claude_cli.find_cli.cache_clear()
    native = _touch(home / ".local/bin" / _EXE)
    assert claude_cli.find_cli() == (str(native),)


@pytest.mark.skipif(os.name != "nt", reason="shim .cmd chỉ có trên Windows")
def test_npm_shim_is_unwrapped(home):
    _touch(home / "AppData/npm/claude.cmd")
    real = _touch(home / "AppData/npm/node_modules/@anthropic-ai/claude-code/bin/claude.exe")
    assert claude_cli.find_cli() == (str(real),)


def test_missing_cli_explains_how_to_fix(home, monkeypatch):
    if os.name != "nt" and any(p.is_file() for p in claude_cli._candidates()):
        pytest.skip("máy có CLI ở chỗ cài chung")
    with pytest.raises(claude_cli.ClaudeCliError, match="Không tìm thấy CLI"):
        claude_cli.find_cli()
    monkeypatch.setattr(config, "CLAUDE_CLI", str(home / "không-có"))
    with pytest.raises(claude_cli.ClaudeCliError, match="LKG_CLAUDE_CLI"):
        claude_cli.find_cli()


def test_build_llm_selects_claude(monkeypatch):
    monkeypatch.setattr(claude_cli_llm.claude_cli, "find_cli", lambda: ("claude",))
    monkeypatch.setattr(config, "LLM_PROVIDER", "claude_cli")
    monkeypatch.setattr(config, "LLM_MODEL", "claude-sonnet-5-6")
    llm = container.build_llm()
    assert isinstance(llm, ClaudeCliLLM) and llm.model_name == "claude-sonnet-5-6"
