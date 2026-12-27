"""
Phát tiến độ của lượt hỏi ra ngoài khi nó đang chạy: bước tra cứu hiện tại và
từng đoạn câu trả lời model vừa viết.

Nơi nhận (API) đăng ký một hàm cho lượt hỏi hiện tại. Phần phát ra chỉ để hiển
thị sớm: kết quả chính thức vẫn là ChatResponse ở cuối lượt. Không ai đăng ký
(CLI, bộ eval, kiểm thử) thì mọi hàm ở đây không làm gì.
"""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Callable, Iterator

# (tên sự kiện, dữ liệu):
#   step  {"label", "detail"}  bước vừa bắt đầu; `label` là động từ, vd "đọc văn bản"
#   delta {"text"}             đoạn chữ mới của câu trả lời
#   reset {}                   bỏ hết chữ đã phát, model viết lại từ đầu
Sink = Callable[[str, dict], None]

# Node mà chữ model viết ra chính là câu trả lời cho người dùng.
ANSWER_NODES = frozenset({"answer", "agent"})

_sink: ContextVar[Sink | None] = ContextVar("progress_sink", default=None)


@contextmanager
def progress_sink(sink: Sink | None) -> Iterator[None]:
    token = _sink.set(sink)
    try:
        yield
    finally:
        _sink.reset(token)


def step(label: str, detail: str = "") -> None:
    sink = _sink.get()
    if sink:
        sink("step", {"label": label, "detail": detail})


class AnswerDraft:
    """Bản nháp của một lời gọi LLM. `as_json`: model trả {"tool_calls": [], "answer": "..."}
    và chỉ nội dung `answer` được phát."""

    def __init__(self, sink: Sink, *, as_json: bool = False):
        self._sink = sink
        self._as_json = as_json
        self._raw = ""
        self._sent = 0

    def restart(self) -> None:
        if self._sent:
            self._sink("reset", {})
        self._raw, self._sent = "", 0

    def feed(self, chunk: str) -> None:
        self._raw += chunk
        text = _partial_answer(self._raw) if self._as_json else self._raw
        if len(text) > self._sent:
            self._sink("delta", {"text": text[self._sent:]})
            self._sent = len(text)


def draft_for(node: str, *, as_json: bool = False) -> AnswerDraft | None:
    sink = _sink.get()
    return AnswerDraft(sink, as_json=as_json) if sink and node in ANSWER_NODES else None


# `tool_calls` khác rỗng thì chưa phải câu trả lời cuối -> không khớp, không phát gì.
_ANSWER_START = re.compile(r'\s*\{\s*(?:"tool_calls"\s*:\s*\[\s*\]\s*,\s*)?"answer"\s*:\s*"')
# Phần chuỗi JSON đã trọn vẹn: dừng trước dấu nháy đóng hoặc mã thoát còn dở.
_STRING_BODY = re.compile(r'(?:[^"\\]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*')


def _partial_answer(raw: str) -> str:
    start = _ANSWER_START.match(raw)
    if not start:
        return ""
    text = json.loads(f'"{_STRING_BODY.match(raw, start.end()).group()}"', strict=False)
    # Nửa đầu của một ký tự ghép (emoji viết dạng \\uXXXX\\uXXXX): chờ nửa sau.
    return text[:-1] if text and "\ud800" <= text[-1] <= "\udbff" else text
