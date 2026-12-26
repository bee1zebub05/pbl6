"""
Xác định văn bản ĐÍCH của một trích dẫn khi số hiệu không đủ để phân biệt.

Số hiệu của trường và của ĐHĐN đánh lại từ đầu mỗi năm: "389/QĐ-ĐHBK" ngày
20/10/2015 và "389/QĐ-ĐHBK" ngày 10/10/2016 là hai văn bản khác nhau. Nối chỉ
theo số hiệu thì trích dẫn tới bản 2016 (không có trong kho) dính vào bản 2015
(có trong kho) và kéo theo trạng thái hiệu lực sai.

Quy tắc: đọc ngày viết ngay sau số hiệu trong câu trích (`context`); NĂM của
ngày đó khác năm ban hành của mọi văn bản cùng số hiệu trong kho thì đích là
văn bản khác, nhận khoá riêng "<số hiệu>@<năm>". Chỉ so NĂM, vì lệch ngày hoặc
tháng đã soi tay đều là lỗi gõ/OCR của cùng một văn bản. Số hiệu đã mang năm
("10/2016/TT-BGDĐT", "43/2019/QH14") vốn duy nhất nên không bao giờ tách.

Dùng chung cho ingest/graph_model.py (dựng cạnh) và
tools/kiem_tra/suy_hieu_luc.py (suy trạng thái) để hai nơi không lệch nhau.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from . import normalize

_DATE_AFTER_NUMBER = re.compile(
    r"\s*,?\s*(?:\([^)]{0,40}\)\s*)?(?:được\s+)?(?:ban hành\s+)?(?:ký\s+)?ngày\s*"
    r"(\d{1,2})\s*(?:/|-|\.|tháng)\s*(\d{1,2})\s*(?:/|-|\.|năm)\s*(\d{4})",
    re.IGNORECASE,
)
_YEAR_IN_NUMBER = re.compile(r"^\w+/\d{4}/|/QH\d", re.IGNORECASE)


def cited_date(number: str, context: str | None) -> str | None:
    """Ngày (ISO) viết ngay sau số hiệu trong câu trích, None nếu câu không ghi."""

    if not context:
        return None
    key = normalize.normalize_document_number(number)
    for found, end in normalize.iter_document_numbers(context):
        if normalize.normalize_document_number(found) != key:
            continue
        match = _DATE_AFTER_NUMBER.match(context, end)
        if match:
            day, month, year = match.groups()
            return normalize.vn_date_to_iso(f"{int(day):02d}/{int(month):02d}/{year}")
    return None


@dataclass
class CitationTargets:
    """Tra khoá đích theo (số hiệu, năm) trên toàn bộ văn bản có trong kho."""

    _by_number: dict[str, list[tuple[str, str | None]]] = field(default_factory=dict)

    @classmethod
    def from_documents(cls, documents: Iterable[dict]) -> "CitationTargets":
        """`documents`: các khối `document` của file JSON."""

        targets = cls()
        for doc in documents:
            iso = normalize.vn_date_to_iso(doc.get("issueDate"))
            entry = (normalize.doc_key(doc), iso[:4] if iso else None)
            number = normalize.normalize_document_number(doc.get("documentNumber") or "")
            entries = targets._by_number.setdefault(number, [])
            if entry not in entries:
                entries.append(entry)
        return targets

    def resolve(self, number: str, context: str | None) -> tuple[str, str | None]:
        """-> (khoá văn bản đích, ngày ISO). Ngày chỉ có khi đích là văn bản
        NGOÀI kho trùng số hiệu với văn bản trong kho."""

        key = normalize.normalize_document_number(number)
        entries = self._by_number.get(key)
        if not entries:
            return key, None
        date = None if _YEAR_IN_NUMBER.search(key) else cited_date(number, context)
        if date is None:
            return entries[0][0], None
        for doc_key, year in entries:
            if year == date[:4]:
                return doc_key, None
        if any(year is None for _, year in entries):  # thiếu ngày thì không đủ căn cứ để tách
            return entries[0][0], None
        return f"{key}@{date[:4]}", date
