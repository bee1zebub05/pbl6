"""
Chuẩn hoá khoá cho legal_knowledge_graph (không import src/vanban/ — module độc lập).

Nguyên tắc: người map chỉ gõ giá trị THÔ (như in trên văn bản); mọi khoá
dùng để MERGE trong Neo4j (normalizedNumber, orgId, contentId, articleId,
personId) đều do các hàm dưới đây suy ra, không bao giờ do người map tự gõ
(trừ khi dùng idOverride) — tránh lặp lại lỗi lệch khoá của pipeline tự động.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path

_DASH_VARIANTS = re.compile(r"[‐‑‒–—−]")
_SO_PREFIX = re.compile(r"^\s*S[ôố]\s*:?\s*", re.IGNORECASE)
_WHITESPACE = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_LEADING_ZERO = re.compile(r"^0+(\d)")
_VN_DATE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")


def deaccent(text: str) -> str:
    """Bỏ dấu tiếng Việt. NFD không tách được nét gạch của Đ/đ nên xử lý riêng."""

    text = text.replace("Đ", "D").replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def _clean_document_number(raw: str) -> str:
    text = unicodedata.normalize("NFC", raw)
    text = _SO_PREFIX.sub("", text)
    text = _DASH_VARIANTS.sub("-", text)
    text = _WHITESPACE.sub(" ", text).strip()
    text = text.strip("/-")
    # Bỏ số 0 thừa ở đầu số hiệu (segment trước dấu "/" đầu tiên), giữ nguyên phần còn lại.
    if "/" in text:
        head, rest = text.split("/", 1)
        head = _LEADING_ZERO.sub(r"\1", head.strip())
        text = f"{head}/{rest}"
    else:
        text = _LEADING_ZERO.sub(r"\1", text)
    return text


# Số hiệu văn bản trong câu tự do:
#   số[/năm]/ký hiệu : "2673/QĐ-ĐHBK", "08/2021/TT-BGDĐT", "30a/2008/NQ-CP",
#                      "16/2006/TTLT/BLĐTBXH-BGDĐT-BTC", "952/QĐ-ĐHBK-KHCN&HTQT"
#   số-loại/cơ quan  : "57-NQ/TW", "02-CTr/BCĐTW" (văn bản của Đảng)
# Ký hiệu phải mở đầu bằng chữ cái — ngày tháng ("12/3/2024"), khoảng năm
# ("2024/2025"), phân số ("3/4") không khớp.
_SYMBOL = r"[A-ZĐ][A-ZĐ0-9&]*(?:[-/][A-ZĐ0-9][A-ZĐ0-9&]*)*"
_DOC_NUMBER_IN_TEXT = re.compile(
    rf"(?<![\w/-])\d{{1,5}}[A-Z]?(?:(?:/\d{{4}})?/{_SYMBOL}|-[A-ZĐ][A-ZĐ]*/{_SYMBOL})(?![\w/&])",
    re.IGNORECASE,
)


def iter_document_numbers(text: str) -> list[tuple[str, int]]:
    """(số hiệu, vị trí kết thúc trong `text`) theo thứ tự xuất hiện, không bỏ trùng."""

    return [(m.group(0), m.end()) for m in _DOC_NUMBER_IN_TEXT.finditer(text)]


def find_document_numbers(text: str) -> list[str]:
    """Các số hiệu văn bản xuất hiện trong câu, bỏ trùng theo khoá chuẩn hoá, giữ thứ tự."""

    found: dict[str, str] = {}
    for match in _DOC_NUMBER_IN_TEXT.finditer(unicodedata.normalize("NFC", text)):
        found.setdefault(normalize_document_number(match.group(0)), match.group(0))
    return list(found.values())


def normalize_document_number(raw: str) -> str:
    """Khoá MERGE của Document (property Neo4j: normalizedNumber) — deaccent +
    uppercase, giữ nguyên dấu '/' và '-'.

    Cùng hình dạng với so_hieu_norm thật trong data/kg/documents.jsonl (vd
    "10/2016/TT-BGDDT", pipeline src/vanban/kg/ — tên property ở đó vẫn giữ
    tiếng Việt, không đụng tới), để hai bên dễ đối chiếu nếu cần ghép dữ liệu
    sau này.
    """

    cleaned = _clean_document_number(raw)
    return deaccent(cleaned).upper()


def doc_key(doc: dict) -> str:
    """Khoá hợp nhất 1 Document dùng để MERGE (`idOverride` ghi đè nếu có,
    không thì suy từ `documentNumber` chuẩn hoá) — dùng chung bởi
    ingest/collision_check.py, ingest/validate.py, ingest/graph_model.py."""

    return doc.get("idOverride") or normalize_document_number(doc.get("documentNumber", ""))


def slug(text: str) -> str:
    """orgId / personId / topicId — deaccent, lowercase, non-alnum -> '_'."""

    lowered = deaccent(text).lower()
    slugged = _NON_ALNUM.sub("_", lowered).strip("_")
    return re.sub(r"_+", "_", slugged)


def org_id(name: str) -> str:
    return slug(name)


def person_id(full_name: str) -> str:
    return slug(full_name)


def topic_id(name: str) -> str:
    return slug(name)


def target_group_id(name: str) -> str:
    return slug(name)


def content_id(doc_key: str, index: int) -> str:
    """index là vị trí 1-based của normativeContent trong mảng normativeContents[]."""

    return f"{doc_key}#nd{index}"


def article_id(parent_key: str, number: str) -> str:
    return f"{parent_key}#{number}"


def vn_date_to_iso(raw: str | None) -> str | None:
    if not raw:
        return None
    match = _VN_DATE.match(raw.strip())
    if not match:
        return None
    day, month, year = (int(x) for x in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


# ============================================================
# authorityLevel (§3 rules/Ontology.md). org-type ưu tiên hơn doc-type: hơn
# nửa kho là "Quyết định" nhưng trải khắp mọi bậc (Bộ, Đại học vùng, trường),
# nên loại văn bản không cho biết bậc thẩm quyền.
# ============================================================

LEVEL_BY_ORG_TYPE: dict[str, int] = {
    "quoc_hoi": 5,
    "chinh_phu": 4,
    "thu_tuong": 3,
    "bo_nganh": 3,
    "dai_hoc_vung": 2,
    "truong_thanh_vien": 1,
}

LEVEL_BY_DOC_TYPE: dict[str, int] = {
    "Hiến pháp": 6,
    "Luật": 5,
    "Pháp lệnh": 5,
    "Nghị định": 4,
    "Thông tư": 3,
    "Thông tư liên tịch": 3,
}


def authority_level(document_type: str, org_type: str | None) -> tuple[int | None, str]:
    """Trả về (level, ghi-chú-nguồn-gốc). None khi không suy được — để graph_model.py
    thử tiếp bằng cách mượn bậc của parentOrg (đơn vị trực thuộc/phòng ban)."""

    if document_type == "Hiến pháp":
        return 6, "onto"
    if org_type and org_type in LEVEL_BY_ORG_TYPE:
        return LEVEL_BY_ORG_TYPE[org_type], "onto"
    if document_type in LEVEL_BY_DOC_TYPE:
        return LEVEL_BY_DOC_TYPE[document_type], "onto: theo-loai"
    return None, "khong-suy-duoc"


def iter_json_files(data_dir: Path) -> list[Path]:
    """Quét đệ quy mọi `*.json` dưới `data_dir`, bỏ qua thư mục con nào có
    tên bắt đầu bằng `_` (quy ước "gác lại, chưa xử lý xong"). Dùng chung
    cho validate.py và collision_check.py — cả hai phải thấy đúng một tập
    file như nhau."""

    return sorted(
        p for p in data_dir.rglob("*.json")
        if not any(part.startswith("_") for part in p.relative_to(data_dir).parts)
    )
