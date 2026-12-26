"""Nối trích dẫn khi hai văn bản trùng số hiệu nhưng khác năm (câu trích lấy từ kho v4)."""

import pytest

from core.citation_target import CitationTargets, cited_date
from core.ingest.graph_model import GraphModel

DOCS = [
    {"documentNumber": "389/QĐ-ĐHBK", "issueDate": "20/10/2015"},
    {"documentNumber": "08/NQ-HĐĐH", "issueDate": "28/01/2022"},
    {"documentNumber": "10/2016/TT-BGDĐT", "issueDate": "05/04/2016"},
    {"documentNumber": "77/QĐ-ĐHBK", "issueDate": None},
    {"documentNumber": "50/QĐ-ĐHBK", "issueDate": "01/02/2018"},
    {"documentNumber": "50/QĐ-ĐHBK", "issueDate": "03/04/2020", "idOverride": "50/QD-DHBK-2020"},
]


@pytest.fixture
def targets():
    return CitationTargets.from_documents(DOCS)


@pytest.mark.parametrize("number, context, expected", [
    ("389/QĐ-ĐHBK", "thay thế Quyết định số 389/QĐ-ĐHBK ngày 10 tháng 10 năm 2016", ("389/QD-DHBK@2016", "2016-10-10")),
    ("389/QĐ-ĐHBK", "theo Quyết định số 389/QĐ-ĐHBK ngày 20/10/2015", ("389/QD-DHBK", None)),
    ("08/NQ-HĐĐH", "Căn cứ Nghị quyết số 08/NQ-HĐĐH ngày 12 tháng 7 năm 2021", ("8/NQ-HDDH@2021", "2021-07-12")),
    # Lệch ngày/tháng trong cùng năm: lỗi gõ, vẫn là văn bản đó.
    ("08/NQ-HĐĐH", "Căn cứ Nghị quyết số 08/NQ-HĐĐH ngày 26/01/2022", ("8/NQ-HDDH", None)),
    # Số hiệu mang năm là duy nhất, năm lệch trong câu trích là lỗi gõ.
    ("10/2016/TT-BGDĐT", "Thông tư số 10/2016/TT-BGDĐT ngày 05/4/2014", ("10/2016/TT-BGDDT", None)),
    ("389/QĐ-ĐHBK", "thay thế Quyết định số 389/QĐ-ĐHBK", ("389/QD-DHBK", None)),
    ("389/QĐ-ĐHBK", None, ("389/QD-DHBK", None)),
    ("77/QĐ-ĐHBK", "Quyết định số 77/QĐ-ĐHBK ngày 01/01/2019", ("77/QD-DHBK", None)),
    ("50/QĐ-ĐHBK", "Quyết định số 50/QĐ-ĐHBK ngày 03/04/2020", ("50/QD-DHBK-2020", None)),
    ("999/QĐ-ĐHBK", "Quyết định số 999/QĐ-ĐHBK ngày 03/04/2020", ("999/QD-DHBK", None)),
])
def test_resolve(targets, number, context, expected):
    assert targets.resolve(number, context) == expected


def test_cited_date_doc_ngay_cua_dung_so_hieu():
    context = "Quyết định số 1/QĐ-A ngày 01/01/2010 và Quyết định số 389/QĐ-ĐHBK ký ngày 10/10/2016"
    assert cited_date("389/QĐ-ĐHBK", context) == "2016-10-10"


def test_cited_date_khong_hop_le():
    assert cited_date("389/QĐ-ĐHBK", "số 389/QĐ-ĐHBK ngày 31/02/2016") is None


def test_graph_model_noi_vao_van_ban_ngoai_kho(targets):
    model = GraphModel(citation_targets=targets)
    model._register_citations("4511/QD-DHBK", {"citations": [{
        "targetDocumentNumber": "389/QĐ-ĐHBK", "relationType": "REPLACES",
        "context": "thay thế Quyết định số 389/QĐ-ĐHBK ngày 10/10/2016"}]})
    assert model.citations[0]["target"] == "389/QD-DHBK@2016"
    assert model.citations[0]["target_raw"] == "389/QĐ-ĐHBK"
    assert model.citations[0]["targetIssueDate"] == "2016-10-10"
