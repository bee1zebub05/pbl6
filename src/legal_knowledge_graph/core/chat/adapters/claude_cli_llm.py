"""
LLMProvider chạy qua CLI `claude` trên máy (core/llm/claude_cli.py).

CLI không nhận định nghĩa tool từ ngoài, nên bước agent được diễn đạt bằng JSON
Schema: model trả danh sách tool muốn gọi HOẶC câu trả lời cuối, adapter đổi
thành AIMessage như mọi provider khác — agent không biết sự khác biệt.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Callable, Sequence

from langchain_core.messages import AIMessage, BaseMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langchain_core.utils.function_calling import convert_to_openai_tool

from ...llm import claude_cli
from ...observability import count_llm_call
from ..ports import M
from ..streaming import AnswerDraft, draft_for
from .langchain_llm import LangChainLLM

Ask = Callable[..., dict[str, Any]]

_ROLES = {"human": "NGƯỜI DÙNG", "ai": "TRỢ LÝ", "tool": "KẾT QUẢ CÔNG CỤ"}

_TOOL_GUIDE = """

## Công cụ
Mỗi lượt trả về MỘT trong hai:
- cần dữ liệu: điền `tool_calls` (tên công cụ và `args` đúng schema), để `answer` rỗng;
- đủ dữ liệu: để `tool_calls` rỗng, viết câu trả lời cuối cho người dùng vào `answer`.
Hệ thống chạy công cụ rồi gửi lại kết quả ở lượt sau.

{tools}"""


def _render(messages: Sequence[BaseMessage]) -> tuple[str, str]:
    """(system prompt, phần còn lại dạng chữ). Một tin nhắn duy nhất thì gửi nguyên văn."""

    system = "\n\n".join(m.text for m in messages if isinstance(m, SystemMessage))
    rest = [m for m in messages if not isinstance(m, SystemMessage)]
    if len(rest) == 1:
        return system, rest[0].text
    parts = []
    for m in rest:
        body = m.text
        if isinstance(m, AIMessage) and m.tool_calls:
            calls = json.dumps([{"name": c["name"], "args": c["args"]} for c in m.tool_calls], ensure_ascii=False)
            body = f"{body}\nGọi công cụ: {calls}".strip()
        label = _ROLES.get(m.type, m.type.upper())
        if isinstance(m, ToolMessage) and m.name:
            label += f" {m.name}"
        parts.append(f"[{label}]\n{body}")
    return system, "\n\n".join(parts)


def _forward_to(draft: AnswerDraft) -> Callable[[str | None], None]:
    return lambda text: draft.restart() if text is None else draft.feed(text)


class ClaudeCliLLM(LangChainLLM):
    provider = "claude_cli"

    def __init__(self, model_name: str, effort: str):
        super().__init__(model_name)
        self._effort = effort
        claude_cli.find_cli()  # thiếu CLI thì báo ngay lúc khởi động, không đợi câu hỏi đầu tiên

    def _call(self, build: Callable[[Ask], Any], messages: list[BaseMessage], info: dict[str, Any]) -> Any:
        info["effort"] = self._effort

        def ask(*, schema: dict | None = None, system_suffix: str = "",
                draft: AnswerDraft | None = None) -> dict[str, Any]:
            system, prompt = _render(messages)
            count_llm_call()
            return claude_cli.run(system + system_suffix, prompt, model=self.model_name, effort=self._effort,
                                  schema=schema, on_text=_forward_to(draft) if draft else None)

        return build(ask)

    def structured(self, schema: type[M], messages: Sequence[BaseMessage], *, node: str) -> M:
        def build(ask: Ask) -> M:
            return schema.model_validate(ask(schema=schema.model_json_schema())["structured_output"])

        return self._invoke(node, build, messages)

    def text(self, messages: Sequence[BaseMessage], *, node: str) -> str:
        draft = draft_for(node)
        return self._invoke(node, lambda ask: AIMessage(str(ask(draft=draft).get("result") or "")),
                            messages).text.strip()

    def invoke_with_tools(self, messages: Sequence[BaseMessage], tools: Sequence[BaseTool], *,
                          node: str) -> AIMessage:
        specs = [convert_to_openai_tool(t)["function"] for t in tools]
        guide = _TOOL_GUIDE.format(tools="\n\n".join(
            f"### {s['name']}\n{s.get('description', '')}\nSchema args: "
            f"{json.dumps(s['parameters'], ensure_ascii=False)}" for s in specs))
        schema = {
            "type": "object",
            "properties": {
                "tool_calls": {"type": "array", "items": {
                    "type": "object",
                    "properties": {"name": {"type": "string", "enum": [s["name"] for s in specs]},
                                   "args": {"type": "object"}},
                    "required": ["name", "args"]}},
                "answer": {"type": "string"},
            },
            "required": ["tool_calls", "answer"],
        }

        def build(ask: Ask) -> AIMessage:
            draft = draft_for(node, as_json=True)
            out = ask(schema=schema, system_suffix=guide, draft=draft)["structured_output"]
            calls = [{"id": f"call_{uuid.uuid4().hex[:12]}", "type": "tool_call", "name": c["name"], "args": c["args"]}
                     for c in out.get("tool_calls") or []]
            if calls and draft:
                draft.restart()  # chữ viết kèm lời gọi công cụ không phải câu trả lời
            return AIMessage(content="" if calls else out.get("answer", ""), tool_calls=calls)

        return self._invoke(node, build, messages)
