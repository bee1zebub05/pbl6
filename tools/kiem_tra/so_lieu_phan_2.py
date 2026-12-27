# -*- coding: utf-8 -*-
"""Tính lại các con số ở phần Dữ liệu của slide và báo cáo, từ dữ liệu trong repo.

    python tools/kiem_tra/so_lieu_phan_2.py            # in mọi con số
    python tools/kiem_tra/so_lieu_phan_2.py --ocr      # OCR lại trang 1 các PDF (cần easyocr, ~15 phút GPU)

Kho cũ (trước khi sửa) không còn trên đĩa nên được đọc thẳng từ lịch sử git.
Công thức và nguồn từng con số: bao_cao/CAN_CU_SO_LIEU_PHAN_2.md
CER, độ đúng so với PDF và độ phủ quan hệ có script riêng, tên ghi ở cuối kết quả in ra.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import statistics
import subprocess
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(GOC / "src"), str(Path(__file__).resolve().parent)]

import am_tiet  # noqa: E402
import trich_do_thi  # noqa: E402

OCR_TRANG_1 = GOC / "data/eval/ocr_trang_1.jsonl"
TRUOC_SUA, SAU_SUA = "ad3e512~1", "ad3e512"      # commit sửa lỗi OCR mức ký tự
DOC_LAI = "e08bc3f~1"                            # commit còn giữ đủ 287 bản Gemma đọc lại


def tu_git(commit: str, thu_muc: str) -> dict[str, str]:
    """{mã văn bản: nội dung} của mọi tệp .txt trong một thư mục ở một commit cũ."""
    chay = lambda *a, **k: subprocess.run(["git", *a], cwd=GOC, capture_output=True, check=True, **k).stdout
    muc = [d.split("\t") for d in chay("ls-tree", "-r", "-z", commit, "--", thu_muc).decode().split("\0") if d]
    muc = [(ten, dau.split()[2]) for dau, ten in muc if ten.endswith(".txt")]
    goi = chay("cat-file", "--batch", input="\n".join(h for _, h in muc).encode())
    ra, p = {}, 0
    for ten, _ in muc:
        het = goi.index(b"\n", p)
        dai = int(goi[p:het].split()[2])
        ra[ten.rsplit("/", 1)[1][:4]] = goi[het + 1:het + 1 + dai].decode("utf-8", "replace").replace("\r\n", "\n")
        p = het + dai + 2
    return ra


def phan(a: int, b: int) -> str:
    return f"{a}/{b} = {100 * a / b:.1f}%".replace(".", ",")


def doc_manifest() -> list[dict]:
    return [json.loads(d) for d in open(GOC / "data/manifest.jsonl", encoding="utf-8")]


def quy_mo(kho: list[dict]) -> None:
    m = doc_manifest()
    print("\n[Slide 16, 17] Quy mô")
    print(f"  tệp PDF {len(m)} | mã văn bản {len({x['doc_id'][:4] for x in m})} | trang {sum(int(x['so_trang'] or 0) for x in m)}")
    nam = Counter((d["document"]["issueDate"] or "không ngày")[-4:] for d in kho)
    print(f"  tệp JSON {len(kho)} | theo năm {dict(sorted(nam.items()))}")
    print(f"  theo loại {dict(Counter(d['document']['documentType'] for d in kho).most_common())}")
    dieu = sum(len(d["articles"]) + sum(len(n["articles"]) for n in d["normativeContents"]) for d in kho)
    print(f"  Điều, mục {dieu} | trích dẫn {sum(len(d['citations']) for d in kho)}")


def _do_lop_chu(p: str):
    from vanban.clean.pdf_text import probe
    return probe(Path(p))[2]


def lop_chu(ex) -> None:
    ds = sorted({str(GOC / x["pdf"]) for x in doc_manifest() if (GOC / x["pdf"]).exists()})
    d = list(ex.map(_do_lop_chu, ds, chunksize=8))
    print("\n[Slide 18] Lớp chữ của PDF: điểm = số chữ cái có dấu / tổng chữ cái, ngưỡng 0,15")
    if d:
        print(f"  {len(d)} tệp có trên máy: tốt {sum(x >= .15 for x in d)} | hỏng dấu {sum(0 <= x < .15 for x in d)}"
              f" | bản scan {sum(x < 0 for x in d)} | phải OCR {phan(sum(x < .15 for x in d), len(d))}")


def nguoi_ky() -> None:
    cu = tu_git(DOC_LAI, "data/clean/text_clean_gemma")
    moi = tu_git(DOC_LAI, "data/clean/text_gemma_moi")
    # Bản thô của mô hình có dấu ** và # quanh tên, bỏ trước khi dò cho công bằng với bản cũ.
    don = lambda t: re.sub(r"(?m)^#{1,6}\s*", "", re.sub(r"\*{1,3}", "", t))
    a = sum(bool(trich_do_thi.tim_nguoi_ky(cu[k])) for k in moi)
    b = sum(bool(trich_do_thi.tim_nguoi_ky(don(t))) for t in moi.values())
    print("\n[Slide 21] Tìm thấy tên người ở khối ký, cùng một bộ tệp")
    print(f"  trước {phan(a, len(moi))} | Gemma đọc lại {phan(b, len(moi))}")


def chon_ban() -> None:
    """Các văn bản lấy bản Gemma đọc lại: nhận ra bằng cách so từ với bản cũ và bản mới."""
    cu = tu_git(DOC_LAI, "data/clean/text_clean_gemma")
    moi = tu_git(DOC_LAI, "data/clean/text_gemma_moi")
    cuoi = tu_git("e08bc3f", "data/clean/text_final")
    don = lambda t: re.sub(r"-+ \[Trang[^\n]*", "", re.sub(r"(?m)^#{1,6}\s*", "", re.sub(r"\*{1,3}", "", t)))
    tu = lambda t: Counter(re.findall(r"\w+", don(t).lower()))
    giong = lambda a, b: 2 * sum((a & b).values()) / max(1, sum(a.values()) + sum(b.values()))
    dai = lambda t: sum(c.isalpha() for c in don(t))
    lay = [k for k in moi if k in cuoi and k in cu
           and giong(tu(cuoi[k]), tu(moi[k])) > giong(tu(cuoi[k]), tu(cu[k]))]
    ky = lambda kho: sum(bool(trich_do_thi.tim_nguoi_ky(don(kho[k]))) for k in lay)
    tv = statistics.median
    print("\n[Slide 22] Văn bản lấy bản đọc lại, xác định bằng so nội dung")
    print(f"  {len(lay)} văn bản | có tên người ký: bản cũ {ky(cu)}, bản mới {ky(moi)}"
          f" | độ dài mới/cũ, trung vị {tv(dai(moi[k]) / max(1, dai(cu[k])) for k in lay):.4f}"
          f" | từ trùng nhau, trung vị {tv(giong(tu(cu[k]), tu(moi[k])) for k in lay):.3f}"
          f" | âm tiết sai, trung vị {tv(_ty_le(don(cu[k])) for k in lay):.4f} -> {tv(_ty_le(don(moi[k])) for k in lay):.4f}")


def kho_cuoi() -> None:
    """text_final so với bản hiệu đính trước khi dựng kho, trên cùng 454 văn bản."""
    cu = tu_git(DOC_LAI, "data/clean/text_clean_gemma")
    moi = {p.name[:4]: p.read_text(encoding="utf-8") for p in (GOC / "data/clean/text_final").rglob("*.txt")}
    don = lambda t: re.sub(r"(?m)^#{1,6}\s*", "", re.sub(r"\*{1,3}", "", t))
    quang_cao = re.compile(r"thuvienphapluat|luatvietnam|thư viện pháp luật", re.I)
    print("\n[Slide 23] Kho cuối so với bản hiệu đính trước đó")
    for ten, dat in (("có tên người ký", lambda t: bool(trich_do_thi.tim_nguoi_ky(don(t)))),
                     ("không còn chữ chìm quảng cáo", lambda t: not quang_cao.search(t))):
        print(f"  {ten}: trước {phan(sum(dat(cu[k]) for k in moi), len(moi))}"
              f" | text_final {phan(sum(dat(t) for t in moi.values()), len(moi))}")


def so_hieu_ngay() -> None:
    from vanban.clean import normalize as nz
    ds = [json.loads(d) for d in open(OCR_TRANG_1, encoding="utf-8")]
    gon = lambda s: re.sub(r"\s+", "", nz.deaccent(s)).upper()

    def dau(t):
        a, b = nz._header_span(t)
        return t[a:b]

    def dung_ngay(t, ngay):
        mau = re.findall(r"ngay\s*(\d+)\s*thang\s*(\d+)\s*nam\s*(\d+)", nz.deaccent(dau(t)).lower())
        dich = tuple(int(x) for x in re.findall(r"\d+", ngay or ""))
        return any(tuple(map(int, x)) == dich for x in mau)

    print("\n[Slide 20] Phần đầu trang 1 có đúng số hiệu, ngày của metadata")
    sau = [nz.fix_header(x["t"], x["so"], x["ngay"]).text for x in ds]
    for ten, dung in (("số hiệu", lambda t, x: bool(re.search(r"(?<!\d)" + re.escape(gon(x["so"])), gon(dau(t))))),
                      ("hậu tố in sẵn", lambda t, x: "/" in x["so"] and gon(x["so"].rsplit("/", 1)[1]) in gon(dau(t))),
                      ("ngày", lambda t, x: dung_ngay(t, x["ngay"]))):
        print(f"  {ten}: trước {phan(sum(dung(x['t'], x) for x in ds), len(ds))}"
              f" | sau chuẩn hoá {phan(sum(dung(t, x) for t, x in zip(sau, ds)), len(ds))}")


def _ty_le(t: str) -> float:
    tong, sai, _ = am_tiet.dem(t)
    return sai / max(tong, 1)


TU = re.compile(r"[^\W\d_]+|\d+|[^\w\s]")


def _bo_thanh(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c not in "\u0300\u0301\u0303\u0309\u0323")
    return unicodedata.normalize("NFC", s)


def _dem_sua(cap: tuple[str, str]) -> Counter:
    """So từng từ của bản trước và bản sau, đếm số từ được sửa theo hai lớp lỗi."""
    r, a, b = Counter(), cap[0].splitlines(), cap[1].splitlines()
    for op, i, j, p, q in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "replace":
            continue
        dong = zip(a[i:j], b[p:q]) if j - i == q - p else [("\n".join(a[i:j]), "\n".join(b[p:q]))]
        for u, v in dong:
            u, v = TU.findall(u), TU.findall(v)
            for o, i1, j1, p1, q1 in difflib.SequenceMatcher(None, u, v, autojunk=False).get_opcodes():
                if o != "replace" or j1 - i1 != q1 - p1:
                    continue
                for s, t in zip(u[i1:j1], v[p1:q1]):
                    x, y = _bo_thanh(s), _bo_thanh(t)
                    if s[0] == "I" and t[0] == "l" and s[1:] == t[1:]:
                        r["I"] += 1
                    elif ("ươ" in y and "ươ" not in x and re.search("[ươ]", x)
                          and x.replace("ư", "u").replace("ơ", "o") == y.replace("ươ", "uo")):
                        r["ươ"] += 1
    return r


def loi_ky_tu(ex) -> None:
    a, b = (tu_git(c, "data/clean/text_final") for c in (TRUOC_SUA, SAU_SUA))
    nay = {p.name[:4]: p.read_text(encoding="utf-8", errors="replace") for p in (GOC / "data/clean/text_final").rglob("*.txt")}
    doi = [k for k in a if a[k] != b[k]]
    r = sum(ex.map(_dem_sua, [(a[k], b[k]) for k in doi], chunksize=4), Counter())
    ke, latex = re.compile(r"(?m)^\s*\|?\s*:?-{3,}.*\|"), re.compile(r"\$|\\[a-z]+\{")
    giam = sum(any(len(m.findall(a[k])) > len(m.findall(b[k])) for m in (ke, latex)) for k in a)
    dem = lambda kho: sum(len(re.findall("(?i)BÁOI", t)) for t in kho.values())
    print(f"\n[Slide 23] Đợt sửa lỗi ký tự, {len(doi)} tệp đổi")
    print(f"  vần ươ {r['ươ']} chỗ | I thay l {r['I']} chỗ | BÁOISố {dem(a) - dem(b)} chỗ | kẻ bảng, LaTeX {giam} tệp")
    print("  Tỷ lệ âm tiết sai = số âm tiết không có trong tiếng Việt / tổng âm tiết, mỗi tệp một tỷ lệ")
    for ten, kho in (("trước đợt sửa", a), ("sau đợt sửa", b), ("hiện tại", nay)):
        t = list(ex.map(_ty_le, kho.values(), chunksize=20))
        print(f"  {ten}: {len(t)} tệp | trung vị {statistics.median(t):.3%} | từ 1% trở lên {sum(x >= .01 for x in t)} tệp")


def hieu_luc(kho: list[dict]) -> None:
    from legal_knowledge_graph.core.citation_target import CitationTargets
    ct = CitationTargets.from_documents(d["document"] for d in kho)
    khoa = lambda d: ct.resolve(d["document"]["documentNumber"], None)[0]
    het = {khoa(d) for d in kho if d["document"]["status"] == "HET_HIEU_LUC"}
    suy = {khoa(d) for d in kho if "Hết hiệu lực: bị" in (d.get("note") or "")}
    print(f"\n[Slide 25] Văn bản hết hiệu lực {len(het)}, trong đó suy từ quan hệ {len(suy)} (tính theo số hiệu)")


def chay_ocr() -> None:
    import easyocr
    import numpy as np
    import pymupdf
    from vanban.clean.ocr_local import _sorted_text
    doc, xong = easyocr.Reader(["vi"], verbose=False), set()
    with open(OCR_TRANG_1, "w", encoding="utf-8", newline="\n") as f:
        for x in doc_manifest():
            p = GOC / x["pdf"]
            if x["pdf"] in xong or not p.exists():
                continue
            xong.add(x["pdf"])
            anh = pymupdf.open(p)[0].get_pixmap(dpi=150, colorspace=pymupdf.csRGB)
            anh = np.frombuffer(anh.samples, np.uint8).reshape(anh.h, anh.w, 3)
            chu = _sorted_text(doc.readtext(anh, paragraph=False, batch_size=16))
            f.write(json.dumps({"ma": x["doc_id"][:4], "so": x["so_hieu"], "ngay": x["ngay_ban_hanh"], "t": chu},
                               ensure_ascii=False) + "\n")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ocr", action="store_true", help="OCR lại trang 1 trước khi đo")
    if ap.parse_args().ocr:
        chay_ocr()
    kho = [json.loads(p.read_text(encoding="utf-8")) for p in (GOC / "data/clean/json/v4").rglob("*.json")]
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        quy_mo(kho)
        lop_chu(ex)
        nguoi_ky()
        chon_ban()
        kho_cuoi()
        so_hieu_ngay()
        loi_ky_tu(ex)
        hieu_luc(kho)
    print("\nScript riêng:\n  CER: tools/kiem_tra/ocr_gold.py cham"
          "\n  Đúng so với PDF: data/eval/kiem_pdf_v4/tinh_sai_lech.py"
          "\n  Độ phủ quan hệ bãi bỏ: tools/kiem_tra/vet_quan_he.py --do")


if __name__ == "__main__":
    main()
