"""Trình bày bằng chứng (dòng Cypher, ngữ cảnh GraphRAG) cho prompt và rút
nguồn trích dẫn — dùng chung cho AnswerService và AgentService."""

from __future__ import annotations

import json
import re
from typing import Any

from ... import config
from ..models import ArticleEvidence, GraphContext, RelatedDocument

_MAX_VALUE_CHARS = 300
# Toàn văn Điều: LLM phải đọc đủ mới trả lời đúng, chỉ chịu ngân sách chung của cả kết quả.
_FULL_TEXT_COLUMNS = frozenset({"text"})


def _short(value: Any, limit: int = _MAX_VALUE_CHARS) -> Any:
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + "…"
    return value


def _show_rows(rows: list[dict]) -> list[dict]:
    budget = config.GRAPH_RAG_CONTEXT_CHARS
    shown = []
    for row in rows:
        item: dict[str, Any] = {}
        for key, value in row.items():
            if key in _FULL_TEXT_COLUMNS and isinstance(value, str):
                room = max(budget, _MAX_VALUE_CHARS)
                item[key] = value if len(value) <= room else \
                    f"{value[:room]}… [đã cắt, còn {len(value) - room} ký tự]"
                budget -= min(len(value), room)
            else:
                item[key] = _short(value)
        shown.append(item)
    return shown


def rows_to_text(rows: list[dict], limit: int, query_limit: int | None = None) -> str:
    """JSON gọn của tối đa `limit` dòng, kèm tổng số dòng. `query_limit` là
    LIMIT của chính truy vấn: số dòng chạm đúng mức đó nghĩa là kết quả đã bị
    cắt, tổng thật có thể lớn hơn — phải nói rõ để LLM không báo sai tổng."""

    shown = _show_rows(rows[:limit])
    body = json.dumps(shown, ensure_ascii=False, default=str)
    notes = []
    if len(rows) > limit:
        notes.append(f"hiển thị {len(shown)}/{len(rows)} dòng")
    if query_limit is not None and len(rows) >= query_limit:
        notes.append(f"ĐÃ CHẠM GIỚI HẠN {query_limit} DÒNG của truy vấn — tổng thật có thể nhiều hơn, "
                     f"hãy nói 'ít nhất {len(rows)}'")
    note = f" ({'; '.join(notes)})" if notes else ""
    return f"{len(rows)} dòng{note}:\n{body}"


_MARKDOWN_BOLD = re.compile(r"\*\*(.+?)\*\*|__(.+?)__", re.S)
_MARKDOWN_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+", re.M)


def to_plain_text(text: str) -> str:
    """Bỏ định dạng markdown (đậm, tiêu đề) mà LLM đôi khi vẫn dùng dù prompt
    cấm — giao diện hiển thị văn bản thuần."""

    text = _MARKDOWN_BOLD.sub(lambda m: m.group(1) or m.group(2), text)
    return _MARKDOWN_HEADING.sub("", text).strip()


def _ref(doc: RelatedDocument) -> str:
    extra = ", ".join(x for x in (doc.issueDate, doc.status) if x)
    title = f" — {_short(doc.title, 120)}" if doc.title else " (chưa có toàn văn trong kho)"
    return f"{doc.documentNumber}{title}{f' ({extra})' if extra else ''}"


def _article_text(a: ArticleEvidence, indent: str = "  ") -> str:
    # Toàn văn Điều thường đã mở đầu bằng "Điều N. <tiêu đề>" — không lặp lại.
    head = ". ".join(x for x in (a.number, a.heading) if x) or a.articleId
    body = a.text if a.number and a.text.startswith(a.number) else f"{head}\n{a.text}"
    inside = f"[thuộc: {_short(a.container, 120)}] " if a.container else ""
    return f"{indent}{inside}{_page_ref(a)}{body}"


def _page_ref(a: ArticleEvidence) -> str:
    """Chỉ ghi số trang PDF khi mốc trang của văn bản đủ tin (độ tin cậy "cao",
    kiểm trên bộ chuẩn: 21/22 Điều đúng trang). Mức thấp hơn thì không ghi, để
    chatbot không dẫn một số trang có thể sai."""
    if a.pageConfidence != "cao" or a.pageStart is None:
        return ""
    end = a.pageEnd if a.pageEnd and a.pageEnd != a.pageStart else None
    return f"[PDF trang {a.pageStart}{f'–{end}' if end else ''}] "


def context_to_text(ctx: GraphContext) -> str:
    """Ngữ cảnh GraphRAG gom theo văn bản: hiệu lực ĐÃ HIỆU CHỈNH theo quan hệ,
    văn bản thay thế / sửa đổi / căn cứ, rồi các Điều liên quan."""

    blocks = []
    for d in ctx.documents:
        meta = " | ".join(x for x in (d.documentType, d.issueDate and f"ban hành {d.issueDate}",
                                      ", ".join(d.issuers) or None) if x)
        lines = [f"[{d.documentNumber}] {_short(d.title or '', 200)}" + (f" | {meta}" if meta else "")]
        if d.supersededBy:
            lines.append(f"Hiệu lực: HET_HIEU_LUC — đã bị thay thế hoặc bãi bỏ bởi "
                         f"{'; '.join(_ref(s) for s in d.supersededBy)}"
                         + (f" (thuộc tính trong kho vẫn ghi {d.status})" if d.status != d.effectiveStatus else ""))
        else:
            lines.append(f"Hiệu lực: {d.effectiveStatus or 'không rõ'}")
        if d.amendedBy:
            lines.append("Đã bị sửa đổi một phần bởi: " + "; ".join(
                _ref(a) + (f" [sửa {a.targetArticle}]" if a.targetArticle else "") for a in d.amendedBy))
        if d.basedOn:
            lines.append("Căn cứ: " + "; ".join(_ref(b) for b in d.basedOn))
        for a in d.articles:
            lines.append(_article_text(a))
            lines += ["  (Điều liền kề) " + _article_text(n).lstrip() for n in a.neighbors]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


# Cột mang số hiệu văn bản trong dòng kết quả template: target ở template quan hệ,
# currentVersion ở template phiên bản hiện hành (văn bản câu trả lời nói tới).
_DOCUMENT_COLUMNS = ("documentNumber", "target", "currentVersion")


def row_document_number(row: dict) -> str | None:
    return next((row[c] for c in _DOCUMENT_COLUMNS if isinstance(row.get(c), str) and row[c]), None)


def document_names(rows: list[dict] | None, context: GraphContext | None, limit: int = 3) -> str:
    """Tên các văn bản trong bằng chứng, để báo cho người dùng đang đọc gì. Ít văn bản thì kèm tiêu đề."""

    titles: dict[str, str | None] = {}
    for d in context.documents if context else []:
        titles[d.documentNumber] = d.title
    for r in rows or []:
        number = row_document_number(r)
        # Dòng theo Điều mang tiêu đề của Điều, không phải của văn bản.
        if number and not titles.get(number):
            titles[number] = None if r.get("articleId") else r.get("title")
    shown = [f"{number} ({_short(title, 80)})" if title and len(titles) <= 2 else number
             for number, title in list(titles.items())[:limit]]
    rest = len(titles) - len(shown)
    return ", ".join(shown) + (f" và {rest} văn bản khác" if rest else "")


def collect_sources(rows: list[dict] | None, hits: list[dict] | None, limit: int = 20) -> list[dict]:
    """Danh sách văn bản / Điều làm nguồn, bỏ trùng, giữ thứ tự xuất hiện."""

    sources: list[dict] = []
    seen: set[tuple] = set()

    def add(item: dict) -> None:
        key = (item.get("documentNumber"), item.get("articleId"), item.get("contentId"))
        if key != (None, None, None) and key not in seen and len(sources) < limit:
            seen.add(key)
            sources.append({k: v for k, v in item.items() if v is not None})

    # Hiệu lực đã hiệu chỉnh theo quan hệ (GraphRAG) thắng cột status thô của dòng Cypher.
    corrected = {h["documentNumber"]: h["effectiveStatus"] for h in hits or []
                 if h.get("documentNumber") and h.get("effectiveStatus")}
    for r in rows or []:
        number = row_document_number(r)
        add({"documentNumber": number, "title": r.get("title"), "status": corrected.get(number, r.get("status")),
             "articleId": r.get("articleId"), "contentId": r.get("contentId")})
    for h in hits or []:
        add({"documentNumber": h.get("documentNumber"), "articleId": h.get("articleId"),
             "title": h.get("heading"), "status": h.get("effectiveStatus") or h.get("status")})
    return sources
