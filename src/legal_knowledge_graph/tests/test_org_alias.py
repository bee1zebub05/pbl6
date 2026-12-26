"""Tên gọi tắt của cơ quan phải về đúng cơ quan, tên lạ thì không được đoán."""

import pytest

from core import normalize
from core.graph_query import entity_resolver
from core.graph_query.entity_resolver import NotFound, Resolved

_ORGS = [
    "Trường Đại học Bách khoa",
    "Trường Đại học Kinh tế",
    "Trường Đại học Sư phạm",
    "Đại học Đà Nẵng",
    "Hội đồng Trường",
    "Hội đồng Đại học Đà Nẵng",
]


@pytest.fixture(autouse=True)
def _orgs(monkeypatch):
    monkeypatch.setattr(entity_resolver, "_org_cache", {normalize.slug(n): n for n in _ORGS})


@pytest.mark.parametrize("mention, expected", [
    ("Trường", "Trường Đại học Bách khoa"),
    ("Nhà trường", "Trường Đại học Bách khoa"),
    ("ĐHBK", "Trường Đại học Bách khoa"),
    ("Trường ĐHBK", "Trường Đại học Bách khoa"),
    ("trường DHBK", "Trường Đại học Bách khoa"),
    ("Trường ĐHBK Đà Nẵng", "Trường Đại học Bách khoa"),
    ("Trường ĐHBK - ĐHĐN", "Trường Đại học Bách khoa"),
    ("Trường ĐHKT", "Trường Đại học Kinh tế"),
    ("Trường ĐHSP", "Trường Đại học Sư phạm"),
    ("ĐHĐN", "Đại học Đà Nẵng"),
    ("Hội đồng Trường", "Hội đồng Trường"),
])
def test_ten_goi_tat(mention, expected):
    assert entity_resolver.resolve_organization(mention, None) == Resolved(normalize.slug(expected))


@pytest.mark.parametrize("mention", ["Trường ĐHXYZ", "Trường Đại học Không Tồn Tại"])
def test_ten_la_khong_doan(mention):
    assert isinstance(entity_resolver.resolve_organization(mention, None), NotFound)
