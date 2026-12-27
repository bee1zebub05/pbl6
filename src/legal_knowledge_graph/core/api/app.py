"""
FastAPI mỏng cho chat UI (frontend/) — nhận câu hỏi, gọi ChatService
(core/chat/), trả JSON. Không có logic nghiệp vụ ở đây.

Lỗi trong graph đã được node tự bọc thành kind="error"; handler dưới đây và
exception_handler toàn cục chỉ là lưới an toàn cuối cho lỗi ngoài graph,
luôn trả JSON {"error": "..."} và không để lộ traceback ra response.
"""

from __future__ import annotations

import contextvars
import json
import logging
import queue
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from .. import config
from ..chat import container
from ..chat.models import ChatResponse

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Dựng chatbot ngay khi server khởi động: cấu hình LLM / embedding sai thì
    # server không lên và báo lỗi rõ, thay vì lỗi 500 ở câu hỏi đầu tiên.
    container.get_chat_service()
    yield
    container.close_connection()


app = FastAPI(title="legal_knowledge_graph chat API", lifespan=lifespan)

# Origin lấy từ LKG_CORS_ORIGINS (mặc định chỉ Vite dev server chạy local).
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error_response(context: str) -> JSONResponse:
    """Log đầy đủ phía server, trả message chung chung cho client."""

    logger.exception(context)
    return JSONResponse(status_code=500, content={"error": context})


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=config.CHAT_MAX_QUESTION_CHARS,
                          description="Câu hỏi tiếng Việt tự nhiên")
    thread_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{1,64}$",
                                  description="Mã hội thoại; bỏ trống để bắt đầu hội thoại mới")


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return _error_response("Lỗi nội bộ")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/graph", response_model=None)
def graph() -> dict | JSONResponse:
    """Văn bản và quan hệ giữa các văn bản, cho trang trực quan đồ thị."""

    try:
        return container.load_graph_view()
    except Exception:
        return _error_response("Lỗi khi đọc đồ thị")


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    # def thường (không async): Starlette chạy trong threadpool, không block
    # event loop — ask() là I/O đồng bộ (Gemini + Neo4j).
    try:
        return container.get_chat_service().ask(req.question, thread_id=req.thread_id)
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": str(exc)})
    except Exception:
        return _error_response("Lỗi khi xử lý câu hỏi")


def _sse(event: str, data: dict | str) -> str:
    """`data`: dict, hoặc chuỗi JSON một dòng đã dựng sẵn."""

    body = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {body}\n\n"


@app.post("/api/chat/stream", response_model=None)
def chat_stream(req: ChatRequest) -> StreamingResponse | JSONResponse:
    """Như /api/chat nhưng trả Server-Sent Events: tiến độ `step`, `delta`, `reset`
    (chat/streaming.py), rồi `done` là ChatResponse đầy đủ hoặc `error` {"error"}."""

    if not req.question.strip():
        return JSONResponse(status_code=422, content={"error": "Câu hỏi rỗng"})
    service = container.get_chat_service()
    events: queue.SimpleQueue[str | None] = queue.SimpleQueue()

    def on_event(event: str, data: dict) -> None:
        events.put(_sse(event, data))

    def work() -> None:
        try:
            response = service.ask(req.question, thread_id=req.thread_id, on_event=on_event)
            events.put(_sse("done", response.model_dump_json()))
        except Exception:
            logger.exception("Lỗi khi xử lý câu hỏi")
            events.put(_sse("error", {"error": "Lỗi khi xử lý câu hỏi"}))
        finally:
            events.put(None)

    # Người dùng đóng trang giữa chừng thì lượt hỏi vẫn chạy nốt để lịch sử hội thoại đầy đủ.
    threading.Thread(target=contextvars.copy_context().run, args=(work,), daemon=True, name="chat-stream").start()
    return StreamingResponse(iter(events.get, None), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
