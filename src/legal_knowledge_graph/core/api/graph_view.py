"""Dữ liệu cho trang trực quan đồ thị: mọi văn bản có quan hệ và quan hệ giữa chúng."""

from __future__ import annotations

from ..db import Neo4jConnection, run_in_session

RELATIONS = ("BASED_ON", "REFERENCES", "AMENDS", "REPLACES", "REPEALS")

_EDGES = """
MATCH (a:Document)-[r]->(b:Document)
WHERE type(r) IN $relations AND a <> b
RETURN DISTINCT elementId(a) AS source, elementId(b) AS target, type(r) AS type
"""

_NODES = """
MATCH (d:Document)
WHERE EXISTS { (d)--(:Document) } OR NOT coalesce(d.isStub, false)
RETURN elementId(d) AS id, d.documentNumber AS number, d.title AS title, d.status AS status,
       toString(d.issueDate) AS issueDate, coalesce(d.isStub, false) AS stub
ORDER BY number, id
"""


def load(connection: Neo4jConnection, *, timeout_seconds: float) -> dict:
    """{nodes, edges}; `edges` là [vị trí nguồn, vị trí đích, loại] trỏ vào `nodes` cho gọn."""

    with connection.session(read_only=True) as s:
        nodes = run_in_session(s, _NODES, {}, timeout_seconds=timeout_seconds).rows
        edges = run_in_session(s, _EDGES, {"relations": list(RELATIONS)}, timeout_seconds=timeout_seconds).rows
    index = {node.pop("id"): i for i, node in enumerate(nodes)}
    return {
        "nodes": nodes,
        "edges": [[index[e["source"]], index[e["target"]], e["type"]] for e in edges
                  if e["source"] in index and e["target"] in index],
    }
