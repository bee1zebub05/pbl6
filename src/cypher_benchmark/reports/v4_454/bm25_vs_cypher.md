# Benchmark các hệ truy hồi — 31 kịch bản

Chạy ngày 27/12/2026 trên graph `legal_knowledge_graph` (Neo4j `LKG_NEO4J_*`), kho v4_454 — gold theo `catalogs/gold_v4_454.json`. Sinh bởi `python run.py bench --compare-bm25`.

| Hệ | Cách trả lời |
|---|---|
| Cypher viết tay | Câu Cypher người viết cho từng case. Mức trần của graph: người viết đã biết câu hỏi |
| Chatbot | Chatbot LangGraph nhận câu tiếng Việt, tự chọn template hoặc tự viết Cypher. Số đo của hệ thống thật |
| BM25 (tiêu đề) | Từ khoá trên tiêu đề + tóm tắt (full-text Neo4j) |
| BM25 toàn văn | Từ khoá trên cả toàn văn các Điều, gộp lên văn bản |
| Vector | Embedding ngữ nghĩa (Gemini) trên các Điều, gộp lên văn bản |
| Hybrid | BM25 toàn văn + Vector, gộp thứ hạng (RRF) |
| Hybrid + KG | Hybrid chọn 5 văn bản hạt giống, KG mở rộng một bước theo căn cứ / sửa đổi / thay thế / bãi bỏ |

P/R/F1: Cypher và Chatbot chấm trên toàn bộ kết quả; các hệ tìm kiếm cắt tại k = số đáp án đúng (có lợi cho chúng). Ground truth S13–S17 và S21–S31 do Claude gán thay người — phiếu kiểm `reports/review_S13_S17.csv`; các case còn lại lấy từ graph đã kiểm.

## Tổng hợp

Trung bình macro trên 29 case có danh sách đáp án, cộng 2 câu đếm:

| Hệ | F1 | P@10 | nDCG@10 | MRR | Câu đếm đúng | Câu không trả lời được |
|---|---|---|---|---|---|---|
| Cypher viết tay | 0.73 | 0.50 | 0.83 | 0.88 | 2/2 | 0/31 |
| Chatbot | 0.56 | 0.43 | 0.71 | 0.76 | 2/2 | 0/31 |
| BM25 (tiêu đề) | 0.24 | 0.20 | 0.34 | 0.37 | 0/2 | 4/31 |
| BM25 toàn văn | 0.29 | 0.22 | 0.39 | 0.45 | 0/2 | 4/31 |
| Vector | 0.45 | 0.29 | 0.56 | 0.64 | 0/2 | 4/31 |
| Hybrid | 0.44 | 0.29 | 0.53 | 0.59 | 0/2 | 4/31 |
| Hybrid + KG | 0.42 | 0.26 | 0.51 | 0.59 | 0/2 | 4/31 |
| Hybrid + rerank | 0.36 | 0.27 | 0.47 | 0.54 | 0/2 | 4/31 |

## F1 theo mức độ

| Mức | Số case | Cypher viết tay | Chatbot | BM25 (tiêu đề) | BM25 toàn văn | Vector | Hybrid | Hybrid + KG | Hybrid + rerank |
|---|---|---|---|---|---|---|---|---|---|
| Mức 1 — 1-hop | 4 | 1.00 | 0.61 | 0.56 | 0.58 | 0.73 | 0.69 | 0.53 | 0.69 |
| Mức 2 — 1-hop nhiều quan hệ | 4 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.07 | 0.00 |
| Mức 3 — multi-hop | 3 | 1.00 | 0.87 | 0.00 | 0.33 | 0.36 | 0.36 | 0.33 | 0.36 |
| Mức 4 — fulltext/hybrid | 15 | 0.47 | 0.29 | 0.31 | 0.33 | 0.57 | 0.56 | 0.57 | 0.41 |
| Mức 5 — tổng hợp, đa điều kiện | 3 | 1.00 | 0.97 | 0.06 | 0.08 | 0.17 | 0.17 | 0.08 | 0.14 |

## Nhóm câu đi theo quan hệ (§6.5)

S08, S09, S10, S11, S16, S20: câu trả lời nằm ở cạnh giữa các văn bản (căn cứ, sửa đổi, thay thế), không nằm trong chữ của văn bản. Đây là nhóm mà Ontology §6.5 yêu cầu KG phải thắng rõ.

| Hệ | F1 | nDCG@10 |
|---|---|---|
| Cypher viết tay | 0.92 | 0.96 |
| Chatbot | 0.77 | 0.82 |
| BM25 (tiêu đề) | 0.00 | 0.05 |
| BM25 toàn văn | 0.17 | 0.19 |
| Vector | 0.18 | 0.19 |
| Hybrid | 0.18 | 0.18 |
| Hybrid + KG | 0.24 | 0.23 |
| Hybrid + rerank | 0.18 | 0.20 |

## F1 từng case

| Case | Câu hỏi | Số đáp án | Cypher viết tay | Chatbot | BM25 (tiêu đề) | BM25 toàn văn | Vector | Hybrid | Hybrid + KG | Hybrid + rerank |
|---|---|---|---|---|---|---|---|---|---|---|
| S01 | Trường Đại học Bách khoa còn văn bản nào đang có hiệu lực? | 84 | 1.00 | 0.75 | 0.76 | 0.77 | 0.86 | 0.87 | 0.64 | 0.87 |
| S02 | Văn bản nào áp dụng cho người học (sinh viên)? | 139 | 1.00 | 0.53 | 0.47 | 0.54 | 0.69 | 0.63 | 0.58 | 0.63 |
| S03 | Trường có văn bản nào về tuyển sinh không? | 20 | 1.00 | 0.18 | 0.40 | 0.55 | 0.70 | 0.70 | 0.30 | 0.70 |
| S04 | Những Quy chế nào đang còn hiệu lực? | 50 | 1.00 | 1.00 | 0.62 | 0.46 | 0.66 | 0.58 | 0.58 | 0.58 |
| S05 | Văn bản 4511/QĐ-ĐHBK nói gì, ai ký, thuộc lĩnh vực nào? | 1 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| S06 | Văn bản 1559/QĐ-BGDĐT có bao nhiêu Điều, nội dung ra sao? | 7 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| S07 | Văn bản 4757/QĐ-ĐHĐN nhắc tới những đơn vị nào? | 5 | 1.00 | 1.00 | – | – | – | – | – | – |
| S08 | Văn bản 4511/QĐ-ĐHBK dựa trên những căn cứ pháp lý nào? | 10 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.30 | 0.00 |
| S09 | Văn bản 3868/QĐ-ĐHBK đã trải qua bao nhiêu lần sửa đổi, thay thế? | 3 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| S10 | Quy chế công tác sinh viên cũ (42/2007/QĐ-BGDĐT) đã bị thay bằng văn bản nào? | 1 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| S11 | Những văn bản nào bị sửa đổi một phần nhưng tổng thể vẫn còn hiệu lực? | 23 | 1.00 | 0.62 | 0.00 | 0.00 | 0.09 | 0.09 | 0.00 | 0.09 |
| S12 | Chuỗi văn bản thay thế nhau trong kho sâu tới mức nào? | (con số) | đúng | đúng | – | – | – | – | – | – |
| S13 | Học phí năm nay quy định ở văn bản nào? | 5 | 0.91 | 0.91 | 0.00 | 0.20 | 0.80 | 0.80 | 0.80 | 0.60 |
| S14 | Điều nào quy định trách nhiệm thi hành? | 508 | 0.75 | 0.08 | 0.37 | 0.37 | 0.63 | 0.58 | 0.58 | 0.58 |
| S15 | Có Nội quy nào liên quan không? | 2 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.50 | 0.50 | 0.00 |
| S16 | Những văn bản gốc thẩm quyền cao nào liên quan tới Đại học Đà Nẵng? | 6 | 0.50 | 0.09 | 0.00 | 0.00 | 0.00 | 0.00 | 0.17 | 0.00 |
| S17 | Cơ quan nào ban hành nhiều văn bản nhất? | 10 | 1.00 | 1.00 | – | – | – | – | – | – |
| S18 | Bao nhiêu văn bản còn hiệu lực, bao nhiêu hết hiệu lực? | (con số) | đúng | đúng | – | – | – | – | – | – |
| S19 | Văn bản nào về Công tác sinh viên, áp dụng cho Người học, do chính Trường ĐHBK ban hành? | 12 | 1.00 | 1.00 | 0.17 | 0.25 | 0.50 | 0.50 | 0.25 | 0.42 |
| S20 | Trong số văn bản còn hiệu lực do Trường ĐHBK ban hành, văn bản nào từng sửa đổi văn bản khác? | 6 | 1.00 | 0.92 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| S21 | Quy định tính điểm trung bình tích lũy và điểm trung bình học kỳ như thế nào? | 2 | 0.29 | 0.18 | 0.50 | 0.50 | 1.00 | 1.00 | 1.00 | 0.50 |
| S22 | Bao nhiêu điểm thì bị cảnh báo học tập hoặc buộc thôi học? | 4 | 0.57 | 0.30 | 0.25 | 0.25 | 0.75 | 0.50 | 0.50 | 0.50 |
| S23 | Nghỉ có lý do chính đáng thì làm thủ tục ở đâu? | 3 | 0.00 | 0.00 | 0.00 | 0.00 | 0.67 | 0.33 | 0.33 | 0.00 |
| S24 | Điều kiện để được xét công nhận tốt nghiệp là gì? | 3 | 0.31 | 0.26 | 0.33 | 0.33 | 0.67 | 0.67 | 0.67 | 0.67 |
| S25 | Xếp hạng tốt nghiệp loại giỏi, xuất sắc cần bao nhiêu điểm? | 4 | 0.50 | 0.08 | 0.25 | 0.25 | 0.00 | 0.25 | 0.25 | 0.25 |
| S26 | Chuẩn đầu ra ngoại ngữ của sinh viên là gì? | 1 | 0.18 | 0.10 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| S27 | Mỗi học kỳ được đăng ký tối thiểu và tối đa bao nhiêu tín chỉ? | 2 | 0.17 | 0.29 | 0.00 | 0.00 | 0.50 | 0.50 | 0.50 | 0.00 |
| S28 | Điều kiện để học cùng lúc hai chương trình là gì? | 3 | 0.67 | 0.46 | 0.67 | 0.67 | 1.00 | 0.67 | 0.67 | 0.67 |
| S29 | Sinh viên được xét học bổng khuyến khích học tập như thế nào? | 5 | 0.27 | 0.16 | 0.40 | 0.40 | 0.60 | 0.40 | 0.40 | 0.40 |
| S30 | Thi hộ hoặc nhờ người thi hộ bị xử lý kỷ luật thế nào? | 4 | 0.67 | 0.40 | 0.25 | 0.25 | 0.25 | 0.50 | 0.50 | 0.25 |
| S31 | Đối tượng nào được miễn, giảm học phí? | 3 | 0.31 | 0.00 | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 |

`–`: hệ không có cách trả lời loại đáp án này (không có index cho tổ chức, không đếm được).

## Chatbot từng câu

| Case | Loại trả lời | Template | Lượt LLM | Thời gian |
|---|---|---|---|---|
| S01 | answer | TPL_DOCS_BY_ORG_STATUS | 3 | 16.6 s |
| S02 | answer | TPL_DOCS_BY_TARGET_GROUP | 3 | 17.5 s |
| S03 | answer | TPL_DOCS_FILTERED | 3 | 14.1 s |
| S04 | answer | TPL_NORMATIVE_CONTENT_BY_TYPE | 3 | 29.7 s |
| S05 | answer | TPL_DOCUMENT_DETAIL | 3 | 14.4 s |
| S06 | answer | TPL_DOC_ARTICLE_LIST | 3 | 17.4 s |
| S07 | answer | TPL_DOC_MENTIONED_ORGS | 3 | 14.0 s |
| S08 | answer | TPL_DOC_LEGAL_BASIS | 3 | 18.1 s |
| S09 | answer | TPL_DOC_VERSION_HISTORY | 3 | 14.6 s |
| S10 | agent_answer | – | 4 | 15.9 s |
| S11 | answer | TPL_AMENDS_TARGET_STILL_ACTIVE | 3 | 16.7 s |
| S12 | answer | TPL_LONGEST_REPLACEMENT_CHAINS | 3 | 15.6 s |
| S13 | agent_answer | – | 4 | 20.2 s |
| S14 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 18.3 s |
| S15 | answer | TPL_NORMATIVE_CONTENT_BY_TYPE | 3 | 15.9 s |
| S16 | agent_answer | – | 5 | 32.9 s |
| S17 | answer | TPL_TOP_ORGS_BY_DOC_COUNT | 3 | 11.3 s |
| S18 | answer | TPL_DOC_DISTRIBUTION_BY_STATUS | 3 | 10.7 s |
| S19 | answer | TPL_DOCS_FILTERED | 3 | 17.2 s |
| S20 | agent_answer | – | 4 | 19.9 s |
| S21 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 22.4 s |
| S22 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 20.7 s |
| S23 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 18.5 s |
| S24 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 17.3 s |
| S25 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 17.5 s |
| S26 | answer | TPL_ARTICLE_SEARCH_FOR_GROUP | 3 | 19.2 s |
| S27 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 18.1 s |
| S28 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 19.3 s |
| S29 | answer | TPL_ARTICLE_SEARCH_FOR_GROUP | 3 | 17.6 s |
| S30 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 17.5 s |
| S31 | answer | TPL_ARTICLE_FULLTEXT_SEARCH | 3 | 20.5 s |

## Top 5 từng hệ (để soi lỗi)

**S01_docs_by_org_active** — Trường Đại học Bách khoa còn văn bản nào đang có hiệu lực?

- Cypher viết tay: 1077/QĐ-ĐHBK, 783/QC-ĐHBK, 5543/QĐ-ĐHBK, 5274/QĐ-ĐHBK, 4532/QĐ-ĐHBK
- Chatbot: 1077/QĐ-ĐHBK, 783/QC-ĐHBK, 5543/QĐ-ĐHBK, 5274/QĐ-ĐHBK, 4532/QĐ-ĐHBK
- BM25 (tiêu đề): 447/QĐ-ĐHBK, 542/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 2888/QĐ-ĐHBK, 2858/QĐ-ĐHĐN
- BM25 toàn văn: 447/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 542/QĐ-ĐHBK, 448/QĐ-ĐHBK, 1616/QĐ-ĐHBK
- Vector: 2465/QĐ-ĐHBK, 542/QĐ-ĐHBK, 487/QĐ-ĐHBK, 338/QĐ-ĐHBK, 1001/QĐ-ĐHBK
- Hybrid: 2465/QĐ-ĐHBK, 542/QĐ-ĐHBK, 338/QĐ-ĐHBK, 23/NQ-HĐT, 1616/QĐ-ĐHBK
- Hybrid + KG: 2465/QĐ-ĐHBK, 542/QĐ-ĐHBK, 338/QĐ-ĐHBK, 23/NQ-HĐT, 1616/QĐ-ĐHBK
- Hybrid + rerank: 2465/QĐ-ĐHBK, 338/QĐ-ĐHBK, 3868/QĐ-ĐHBK, 2569/QĐ-ĐHBK, 2652/QĐ-ĐHBK

**S02_docs_by_target_group** — Văn bản nào áp dụng cho người học (sinh viên)?

- Cypher viết tay: 3604/QĐ-ĐHBK, 07/2026/TT-BGDĐT, 61/2026/TT-BGDĐT, 1061/QĐ-BGDĐT, 10/2026/TT-BGDĐT
- Chatbot: 3107/QĐ-ĐHĐN, 61/2026/TT-BGDĐT, 56/2026/TT-BGDĐT, 49/2026/TT-BGDĐT, 53/2026/TT-BGDĐT
- BM25 (tiêu đề): 10/2026/NQ-CP, 02/2025/TT-BGDĐT, 1414/QĐ-ĐHBK, 2888/QĐ-ĐHBK, 01/2011/TT-BNV
- BM25 toàn văn: 2058/QĐ-ĐHĐN, 80/2015/QH13, 4420/QĐ-ĐHBK, 3226/QĐ-ĐHĐN, 2888/QĐ-ĐHBK
- Vector: 10/2016/TT-BGDĐT, 08/2012/QH13, 4420/QĐ-ĐHBK, 81/2021/NĐ-CP, 27/2009/TT-BGDĐT
- Hybrid: 4420/QĐ-ĐHBK, 2058/QĐ-ĐHĐN, 3226/QĐ-ĐHĐN, 1980/QĐ-ĐHBK, 4511/QĐ-ĐHBK
- Hybrid + KG: 4420/QĐ-ĐHBK, 2058/QĐ-ĐHĐN, 3226/QĐ-ĐHĐN, 1980/QĐ-ĐHBK, 4511/QĐ-ĐHBK
- Hybrid + rerank: 4420/QĐ-ĐHBK, 2058/QĐ-ĐHĐN, 81/2021/NĐ-CP, 29/QĐ-ĐHBK, 3758/QĐ-ĐHĐN

**S03_docs_by_topic** — Trường có văn bản nào về tuyển sinh không?

- Cypher viết tay: 1478/QĐ-ĐHĐN, 06/2026/TT-BGDĐT, 53/2026/TT-BGDĐT, 4757/QĐ-ĐHĐN, 2414/QĐ-ĐHĐN
- Chatbot: 1340/QĐ-ĐHBK, 1609/QĐ-ĐHBK
- BM25 (tiêu đề): 447/QĐ-ĐHBK, 2888/QĐ-ĐHBK, 3297/QĐ-ĐHĐN, 542/QĐ-ĐHBK, 1609/QĐ-ĐHBK
- BM25 toàn văn: 3297/QĐ-ĐHĐN, 09/2020/TT-BGDĐT, 1609/QĐ-ĐHBK, 06/2026/TT-BGDĐT, 2465/QĐ-ĐHBK
- Vector: 1609/QĐ-ĐHBK, 2414/QĐ-ĐHĐN, 06/2026/TT-BGDĐT, 2971/QĐ-ĐHBK, 07/2020/TT-BGDĐT
- Hybrid: 1609/QĐ-ĐHBK, 06/2026/TT-BGDĐT, 09/2020/TT-BGDĐT, 4481/QĐ-ĐHĐN, 3297/QĐ-ĐHĐN
- Hybrid + KG: 1609/QĐ-ĐHBK, 06/2026/TT-BGDĐT, 09/2020/TT-BGDĐT, 4481/QĐ-ĐHĐN, 3297/QĐ-ĐHĐN
- Hybrid + rerank: 1609/QĐ-ĐHBK, 09/2020/TT-BGDĐT, 06/2026/TT-BGDĐT, 1841/QĐ-ĐHĐN, 53/2026/TT-BGDĐT

**S04_normative_content_active** — Những Quy chế nào đang còn hiệu lực?

- Cypher viết tay: 10/2016/TT-BGDDT#nd1, 30/2018/TT-BGDDT#nd1, 16/2015/TT-BGDDT#nd1, 2721/QD-DHDN#nd1, 5/NQ-HDT#nd1
- Chatbot: 3107/QD-DHDN#nd1, 56/2026/TT-BGDDT#nd1, 53/2026/TT-BGDDT#nd1, 2414/QD-DHDN#nd1, 1609/QD-BGDDT#nd1
- BM25 (tiêu đề): 4511/QD-DHBK#nd1, 2640/QD-BKHDT#nd1, 1749/QD-BGDDT#nd1, 998/QD-DHDN#nd1, 1676/QD-DHDN#nd2
- BM25 toàn văn: 5/NQ-HDDH#nd1, 4511/QD-DHBK#nd1, 1676/QD-DHDN#nd1, 5/NQ-HDT#nd1, 1250/QD-DHBK#nd1
- Vector: 1474/QD-DHBK#nd1, 1199/QD-DHBK#nd1, 1250/QD-DHBK#nd1, 595/QD-DHBK#nd1, 5/NQ-HDT#nd1
- Hybrid: 5/NQ-HDDH#nd1, 1250/QD-DHBK#nd1, 5/NQ-HDT#nd1, 1474/QD-DHBK#nd1, 1199/QD-DHBK#nd1
- Hybrid + KG: 5/NQ-HDDH#nd1, 1250/QD-DHBK#nd1, 5/NQ-HDT#nd1, 1474/QD-DHBK#nd1, 1199/QD-DHBK#nd1
- Hybrid + rerank: 5/NQ-HDDH#nd1, 2352/QD-DHBK#nd1, 1474/QD-DHBK#nd1, 1250/QD-DHBK#nd1, 1177/QD-DHBK#nd1

**S05_document_detail** — Văn bản 4511/QĐ-ĐHBK nói gì, ai ký, thuộc lĩnh vực nào?

- Cypher viết tay: 4511/QĐ-ĐHBK
- Chatbot: 4511/QĐ-ĐHBK
- BM25 (tiêu đề): 42/2020/TT-BGDĐT, 08/2025/TT-BGDĐT, 618/QĐ-BGDĐT, 2465/QĐ-ĐHBK, 754/QĐ-BGDĐT
- BM25 toàn văn: 2465/QĐ-ĐHBK, 42/2020/TT-BGDĐT, 01/2011/TT-BNV, 30/2020/NĐ-CP, 08/2025/TT-BGDĐT
- Vector: 1605/QĐ-ĐHBK, 3536/QĐ-ĐHBK, 23/NQ-HĐT, 1216/QĐ-ĐHBK, 595/QĐ-ĐHBK
- Hybrid: 2465/QĐ-ĐHBK, 1616/QĐ-ĐHBK, 2155/QĐ-ĐHBK, 3646/QĐ-ĐHBK, 800/QĐ-ĐHBK
- Hybrid + KG: 2465/QĐ-ĐHBK, 1616/QĐ-ĐHBK, 2155/QĐ-ĐHBK, 3646/QĐ-ĐHBK, 800/QĐ-ĐHBK
- Hybrid + rerank: 1616/QĐ-ĐHBK, 1605/QĐ-ĐHBK, 595/QĐ-ĐHBK, 2155/QĐ-ĐHBK, 2465/QĐ-ĐHBK

**S06_document_articles** — Văn bản 1559/QĐ-BGDĐT có bao nhiêu Điều, nội dung ra sao?

- Cypher viết tay: 1559/QD-BGDDT#Điều 5, 1559/QD-BGDDT#Điều 3, 1559/QD-BGDDT#Điều 7, 1559/QD-BGDDT#Điều 6, 1559/QD-BGDDT#Điều 2
- Chatbot: 1559/QD-BGDDT#Điều 1, 1559/QD-BGDDT#Điều 2, 1559/QD-BGDDT#Điều 3, 1559/QD-BGDDT#Điều 4, 1559/QD-BGDDT#Điều 5
- BM25 (tiêu đề): 1616/QD-DHBK#nd1#14, 4801/QD-DHDN#nd1#Điều 14, 1616/QD-DHBK#nd1#Điều 14, 2858/QD-DHDN#nd1#3, 806/QD-DHBK#nd1#Điều 18
- BM25 toàn văn: 1616/QD-DHBK#nd1#14, 4801/QD-DHDN#nd1#Điều 14, 1616/QD-DHBK#nd1#Điều 14, 2858/QD-DHDN#nd1#3, 806/QD-DHBK#nd1#Điều 18
- Vector: 4/2016/TT-BGDDT#Điều 1, 2851/BGDDT-TDKT#Điều 1, 821/QD-BGDDT#Điều 2, 16/2015/TT-BGDDT#Điều 2, 23/2016/TT-BGDDT#Điều 13
- Hybrid: 30/2020/TT-BGDDT#Điều 1, 30/2020/TT-BGDDT#Điều 2, 46/2021/TT-BGDDT#Điều 1, 80/2015/QH13#Điều 11, 1749/QD-BGDDT#Điều 2
- Hybrid + KG: 30/2020/TT-BGDDT#Điều 1, 30/2020/TT-BGDDT#Điều 2, 46/2021/TT-BGDDT#Điều 1, 80/2015/QH13#Điều 11, 1749/QD-BGDDT#Điều 2
- Hybrid + rerank: 1749/QD-BGDDT#Điều 2, 46/2021/TT-BGDDT#Điều 1, 30/2020/TT-BGDDT#Điều 1, 30/2020/TT-BGDDT#Điều 2, 821/QD-BGDDT#Điều 2

**S07_document_mentions** — Văn bản 4757/QĐ-ĐHĐN nhắc tới những đơn vị nào?

- Cypher viết tay: bo_giao_duc_va_dao_tao, dai_hoc_da_nang, chinh_phu, hoi_dong_dai_hoc_da_nang, thu_tuong_chinh_phu
- Chatbot: bo_giao_duc_va_dao_tao, chinh_phu, hoi_dong_dai_hoc_da_nang, thu_tuong_chinh_phu, dai_hoc_da_nang

**S08_document_based_on** — Văn bản 4511/QĐ-ĐHBK dựa trên những căn cứ pháp lý nào?

- Cypher viết tay: 08/NQ-HĐĐH, 32/CP, 17/2021/TT-BGDĐT, 08/2021/TT-BGDĐT, 05/NQ-HĐT
- Chatbot: 22/NQ-HĐT, 08/NQ-HĐĐH, 17/2021/TT-BGDĐT, 08/2021/TT-BGDĐT, 05/NQ-HĐT
- BM25 (tiêu đề): 80/2015/QH13, 2888/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 448/QĐ-ĐHBK, 46/2021/TT-BGDĐT
- BM25 toàn văn: 80/2015/QH13, 448/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 01/2011/TT-BNV, 2888/QĐ-ĐHBK
- Vector: 1605/QĐ-ĐHBK, 36/QĐ-ĐHĐN, 1676/QĐ-ĐHĐN, 3536/QĐ-ĐHBK, 2888/QĐ-ĐHBK
- Hybrid: 2888/QĐ-ĐHBK, 80/2015/QH13, 1616/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 4801/QĐ-ĐHĐN
- Hybrid + KG: 2888/QĐ-ĐHBK, 80/2015/QH13, 1616/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 4801/QĐ-ĐHĐN
- Hybrid + rerank: 1605/QĐ-ĐHBK, 1216/QĐ-ĐHBK, 1616/QĐ-ĐHBK, 783/QC-ĐHBK, 2465/QĐ-ĐHBK

**S09_amend_replace_chain** — Văn bản 3868/QĐ-ĐHBK đã trải qua bao nhiêu lần sửa đổi, thay thế?

- Cypher viết tay: 760/QĐ-ĐHBK, 2652/QĐ-ĐHBK, 2929/QĐ-ĐHBK
- Chatbot: 2929/QĐ-ĐHBK, 2652/QĐ-ĐHBK, 760/QĐ-ĐHBK
- BM25 (tiêu đề): 10/2026/NQ-CP, 800/QĐ-ĐHBK, 3237/QĐ-ĐHĐN, 2465/QĐ-ĐHBK, 4495/QĐ-ĐHĐN
- BM25 toàn văn: 800/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 80/2015/QH13, 4495/QĐ-ĐHĐN, 3237/QĐ-ĐHĐN
- Vector: 423/QĐ-ĐHBK, 542/QĐ-ĐHBK, 338/QĐ-ĐHBK, 3646/QĐ-ĐHBK, 1478/QĐ-ĐHBK
- Hybrid: 542/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 800/QĐ-ĐHBK, 5166/QĐ-ĐHĐN, 338/QĐ-ĐHBK
- Hybrid + KG: 542/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 800/QĐ-ĐHBK, 5166/QĐ-ĐHĐN, 338/QĐ-ĐHBK
- Hybrid + rerank: 338/QĐ-ĐHBK, 542/QĐ-ĐHBK, 1214/QĐ-ĐHBK, 800/QĐ-ĐHBK, 423/QĐ-ĐHBK

**S10_replaced_by** — Quy chế công tác sinh viên cũ (42/2007/QĐ-BGDĐT) đã bị thay bằng văn bản nào?

- Cypher viết tay: 10/2016/TT-BGDĐT
- Chatbot: 10/2016/TT-BGDĐT
- BM25 (tiêu đề): 05/2022/QĐ-TTg, 10/2026/NQ-CP, 800/QĐ-ĐHBK, 07/2024/TT-BGDĐT, 1325/QĐ-BGDĐT
- BM25 toàn văn: 10/2016/TT-BGDĐT, 42/2020/TT-BGDĐT, 05/2022/QĐ-TTg, 2721/QĐ-ĐHĐN, 10/2026/TT-BGDĐT
- Vector: 10/2016/TT-BGDĐT, 973/QĐ-ĐHĐN, 27/2009/TT-BGDĐT, 1325/QĐ-BGDĐT, 1001/QĐ-ĐHBK
- Hybrid: 10/2016/TT-BGDĐT, 2721/QĐ-ĐHĐN, 1001/QĐ-ĐHBK, 27/2009/TT-BGDĐT, 1325/QĐ-BGDĐT
- Hybrid + KG: 10/2016/TT-BGDĐT, 2721/QĐ-ĐHĐN, 1001/QĐ-ĐHBK, 27/2009/TT-BGDĐT, 1325/QĐ-BGDĐT
- Hybrid + rerank: 10/2016/TT-BGDĐT, 1325/QĐ-BGDĐT, 27/2009/TT-BGDĐT, 1001/QĐ-ĐHBK, 16/2015/TT-BGDĐT

**S11_amends_target_still_active** — Những văn bản nào bị sửa đổi một phần nhưng tổng thể vẫn còn hiệu lực?

- Cypher viết tay: 02/2011/QH13, 05/NQ-HĐT, 08/2012/QH13, 10/2016/TT-BGDĐT, 106/2020/NĐ-CP
- Chatbot: 02/2011/QH13, 42/2013/QH13, 05/NQ-HĐT, 22/NQ-HĐT, 08/2012/QH13
- BM25 (tiêu đề): 01/2011/TT-BNV, 10/2026/NQ-CP, 754/QĐ-BGDĐT, 447/QĐ-ĐHBK, 79/2020/NĐ-CP
- BM25 toàn văn: 01/2011/TT-BNV, 80/2015/QH13, 30/2020/NĐ-CP, 36/2009/QH12, 1274/QĐ-ĐHBK
- Vector: 10/2026/NQ-CP, 80/2015/QH13, 5166/QĐ-ĐHĐN, 542/QĐ-ĐHBK, 1351/QĐ-ĐHĐN
- Hybrid: 80/2015/QH13, 542/QĐ-ĐHBK, 5166/QĐ-ĐHĐN, 01/2011/TT-BNV, 10/2026/NQ-CP
- Hybrid + KG: 80/2015/QH13, 542/QĐ-ĐHBK, 5166/QĐ-ĐHĐN, 01/2011/TT-BNV, 10/2026/NQ-CP
- Hybrid + rerank: 80/2015/QH13, 05/NQ-HĐT, 595/QĐ-ĐHBK, 5166/QĐ-ĐHĐN, 1199/QĐ-ĐHBK

**S13_fulltext_doc_content** — Học phí năm nay quy định ở văn bản nào?

- Cypher viết tay: 3443/ĐHĐN-KHTC, 81/2021/NĐ-CP, 09/2016/TTLT-BGDĐT-BTC-BLĐTBXH, 4532/QĐ-ĐHBK, 97/2023/NĐ-CP
- Chatbot: 4809/QĐ-ĐHĐN, 4532/QĐ-ĐHBK, 3443/ĐHĐN-KHTC, 97/2023/NĐ-CP, 81/2021/NĐ-CP
- BM25 (tiêu đề): 447/QĐ-ĐHBK, 448/QĐ-ĐHBK, 80/2015/QH13, 542/QĐ-ĐHBK, 2888/QĐ-ĐHBK
- BM25 toàn văn: 80/2015/QH13, 5166/QĐ-ĐHĐN, 81/2021/NĐ-CP, 01/2011/TT-BNV, 542/QĐ-ĐHBK
- Vector: 97/2023/NĐ-CP, 3443/ĐHĐN-KHTC, 81/2021/NĐ-CP, 09/2016/TTLT-BGDĐT-BTC-BLĐTBXH, 43/2019/QH14
- Hybrid: 81/2021/NĐ-CP, 09/2016/TTLT-BGDĐT-BTC-BLĐTBXH, 97/2023/NĐ-CP, 3443/ĐHĐN-KHTC, 42/2020/TT-BGDĐT
- Hybrid + KG: 81/2021/NĐ-CP, 09/2016/TTLT-BGDĐT-BTC-BLĐTBXH, 97/2023/NĐ-CP, 3443/ĐHĐN-KHTC, 42/2020/TT-BGDĐT
- Hybrid + rerank: 43/2019/QH14, 81/2021/NĐ-CP, 97/2023/NĐ-CP, 08/2012/QH13, 09/2016/TTLT-BGDĐT-BTC-BLĐTBXH

**S14_fulltext_article** — Điều nào quy định trách nhiệm thi hành?

- Cypher viết tay: 19/2024/TT-BGDDT#Điều 6, 3226/QD-DHDN#nd1#Điều 25, 1489/QD-DHDN#nd1#Điều 36, 232/2026/ND-CP#Điều 19, 69/2017/ND-CP#Điều 5
- Chatbot: 19/2024/TT-BGDDT#Điều 6, 1489/QD-DHDN#nd1#Điều 36, 3226/QD-DHDN#nd1#Điều 25, 232/2026/ND-CP#Điều 19, 69/2017/ND-CP#Điều 5
- BM25 (tiêu đề): 1489/QD-DHDN#nd1#Điều 36, 3226/QD-DHDN#nd1#Điều 25, 77/2021/ND-CP#Điều 8, 30/2020/ND-CP#Điều 38, 5/2021/TT-TTCP#Điều 31
- BM25 toàn văn: 3226/QD-DHDN#nd1#Điều 25, 1489/QD-DHDN#nd1#Điều 36, 77/2021/ND-CP#Điều 8, 30/2020/ND-CP#Điều 38, 5/2021/TT-TTCP#Điều 31
- Vector: 98/2023/ND-CP#Điều 117, 84/2020/ND-CP#Điều 12, 48/2023/ND-CP#Điều 3, 28/2013/ND-CP#Điều 13, 53/2022/ND-CP#Điều 30
- Hybrid: 28/2013/ND-CP#Điều 13, 84/2020/ND-CP#Điều 12, 98/2023/ND-CP#Điều 117, 1489/QD-DHDN#nd1#Điều 36, 232/2026/ND-CP#Điều 19
- Hybrid + KG: 28/2013/ND-CP#Điều 13, 84/2020/ND-CP#Điều 12, 98/2023/ND-CP#Điều 117, 1489/QD-DHDN#nd1#Điều 36, 232/2026/ND-CP#Điều 19
- Hybrid + rerank: 30/2020/ND-CP#Điều 38, 43/2023/ND-CP#Điều 70, 28/2013/ND-CP#Điều 13, 232/2026/ND-CP#Điều 19, 48/2023/ND-CP#Điều 3

**S15_fulltext_content** — Có Nội quy nào liên quan không?

- Cypher viết tay: 176/QD-DHBK#nd1, 479/QD-DHBK#nd1
- Chatbot: 479/QD-DHBK#nd1, 176/QD-DHBK#nd1
- BM25 (tiêu đề): 1779/QD-DHBK#nd1, 1829/QD-BGDDT#nd1, 1841/QD-DHDN#nd1, 36/QD-DHDN#nd1, 1676/QD-DHDN#nd1
- BM25 toàn văn: 1829/QD-BGDDT#nd1, 423/QD-DHBK#nd1, 5166/QD-DHDN#nd1, 1676/QD-DHDN#nd1, 36/QD-DHDN#nd1
- Vector: 1/2011/TT-BNV#nd1, 16/2015/TT-BGDDT#nd1, 973/QD-DHDN#nd1, 479/QD-DHBK#nd1, 2352/QD-DHBK#nd1
- Hybrid: 973/QD-DHDN#nd1, 479/QD-DHBK#nd1, 16/2015/TT-BGDDT#nd1, 423/QD-DHBK#nd1, 1676/QD-DHDN#nd1
- Hybrid + KG: 973/QD-DHDN#nd1, 479/QD-DHBK#nd1, 16/2015/TT-BGDDT#nd1, 423/QD-DHBK#nd1, 1676/QD-DHDN#nd1
- Hybrid + rerank: 551/QD-DHDN#nd1, 16/2015/TT-BGDDT#nd1, 423/QD-DHBK#nd1, 1/2011/TT-BNV#nd1, 973/QD-DHDN#nd1

**S16_hybrid_expand** — Những văn bản gốc thẩm quyền cao nào liên quan tới Đại học Đà Nẵng?

- Cypher viết tay: 32/CP, 10/2020/TT-BGDĐT, 08/2021/TT-BGDĐT, 08/2014/TT-BGDĐT, 99/2019/NĐ-CP
- Chatbot: 99/2019/NĐ-CP, 30/2020/NĐ-CP, 86/2018/NĐ-CP, 85/2023/NĐ-CP, 05/NQ-HĐĐH
- BM25 (tiêu đề): 806/QĐ-ĐHBK, 2888/QĐ-ĐHBK, 3107/QĐ-ĐHĐN, 542/QĐ-ĐHBK, 5166/QĐ-ĐHĐN
- BM25 toàn văn: 806/QĐ-ĐHBK, 1356/QĐ-ĐHĐN, 2858/QĐ-ĐHĐN, 2465/QĐ-ĐHBK, 447/QĐ-ĐHBK
- Vector: 5166/QĐ-ĐHĐN, 2858/QĐ-ĐHĐN, 1356/QĐ-ĐHĐN, 3107/QĐ-ĐHĐN, 3109/QĐ-ĐHĐN
- Hybrid: 1356/QĐ-ĐHĐN, 2858/QĐ-ĐHĐN, 5166/QĐ-ĐHĐN, 806/QĐ-ĐHBK, 3107/QĐ-ĐHĐN
- Hybrid + KG: 1356/QĐ-ĐHĐN, 2858/QĐ-ĐHĐN, 5166/QĐ-ĐHĐN, 806/QĐ-ĐHBK, 3107/QĐ-ĐHĐN
- Hybrid + rerank: 1356/QĐ-ĐHĐN, 5166/QĐ-ĐHĐN, 542/QĐ-ĐHBK, 2858/QĐ-ĐHĐN, 32/NQ-HĐĐH

**S17_top_organizations** — Cơ quan nào ban hành nhiều văn bản nhất?

- Cypher viết tay: Bộ Giáo dục và Đào tạo, Trường Đại học Bách khoa, Đại học Đà Nẵng, Quốc hội, Chính phủ
- Chatbot: Bộ Giáo dục và Đào tạo, Trường Đại học Bách khoa, Đại học Đà Nẵng, Quốc hội, Chính phủ

**S19_multi_facet_and** — Văn bản nào về Công tác sinh viên, áp dụng cho Người học, do chính Trường ĐHBK ban hành?

- Cypher viết tay: 1088/QĐ-ĐHBK, 806/QĐ-ĐHBK, 1274/QĐ-ĐHBK, 1414/QĐ-ĐHBK, 3337/QĐ-ĐHBK
- Chatbot: 5543/QĐ-ĐHBK, 3707/QĐ-ĐHBK, 4420/QĐ-ĐHBK, 1216/QĐ-ĐHBK, 1088/QĐ-ĐHBK
- BM25 (tiêu đề): 1414/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 2721/QĐ-ĐHĐN, 1001/QĐ-ĐHBK, 10/2026/NQ-CP
- BM25 toàn văn: 2465/QĐ-ĐHBK, 1616/QĐ-ĐHBK, 2721/QĐ-ĐHĐN, 10/2016/TT-BGDĐT, 1001/QĐ-ĐHBK
- Vector: 1001/QĐ-ĐHBK, 1216/QĐ-ĐHBK, 1616/QĐ-ĐHBK, 1214/QĐ-ĐHBK, 2231/QĐ-ĐHBK
- Hybrid: 1616/QĐ-ĐHBK, 1001/QĐ-ĐHBK, 1216/QĐ-ĐHBK, 4420/QĐ-ĐHBK, 3646/QĐ-ĐHBK
- Hybrid + KG: 1616/QĐ-ĐHBK, 1001/QĐ-ĐHBK, 1216/QĐ-ĐHBK, 4420/QĐ-ĐHBK, 3646/QĐ-ĐHBK
- Hybrid + rerank: 4420/QĐ-ĐHBK, 1001/QĐ-ĐHBK, 3337/QĐ-ĐHBK, 2347/QĐ-ĐHBK, 1216/QĐ-ĐHBK

**S20_active_org_docs_that_amend** — Trong số văn bản còn hiệu lực do Trường ĐHBK ban hành, văn bản nào từng sửa đổi văn bản khác?

- Cypher viết tay: 1121/QĐ-ĐHBK, 1088/QĐ-ĐHBK, 1077/QĐ-ĐHBK, 2525/QĐ-ĐHBK, 3707/QĐ-ĐHBK
- Chatbot: 1077/QĐ-ĐHBK, 3707/QĐ-ĐHBK, 1690/QĐ-ĐHBK, 1088/QĐ-ĐHBK, 22/NQ-HĐT
- BM25 (tiêu đề): 447/QĐ-ĐHBK, 80/2015/QH13, 2465/QĐ-ĐHBK, 42/2020/TT-BGDĐT, 01/2011/TT-BNV
- BM25 toàn văn: 80/2015/QH13, 447/QĐ-ĐHBK, 01/2011/TT-BNV, 2465/QĐ-ĐHBK, 1616/QĐ-ĐHBK
- Vector: 2465/QĐ-ĐHBK, 338/QĐ-ĐHBK, 1616/QĐ-ĐHBK, 1478/QĐ-ĐHBK, 542/QĐ-ĐHBK
- Hybrid: 2465/QĐ-ĐHBK, 1616/QĐ-ĐHBK, 542/QĐ-ĐHBK, 447/QĐ-ĐHBK, 2888/QĐ-ĐHBK
- Hybrid + KG: 2465/QĐ-ĐHBK, 1616/QĐ-ĐHBK, 542/QĐ-ĐHBK, 447/QĐ-ĐHBK, 2888/QĐ-ĐHBK
- Hybrid + rerank: 1616/QĐ-ĐHBK, 2465/QĐ-ĐHBK, 338/QĐ-ĐHBK, 542/QĐ-ĐHBK, 2652/QĐ-ĐHBK

**S21_gpa_rule** — Quy định tính điểm trung bình tích lũy và điểm trung bình học kỳ như thế nào?

- Cypher viết tay: 2231/QD-DHBK#nd1#Điều 4, 56/2026/TT-BGDDT#nd1#Điều 14, 2244/QD-DHBK#nd1#Điều 12, 2244/QD-DHBK#nd1#Điều 11, 2244/QD-DHBK#nd1#Điều 10
- Chatbot: 56/2026/TT-BGDDT#nd1#Điều 13, 8/2021/TT-BGDDT#nd1#Điều 10, 2244/QD-DHBK#nd1#Điều 9, 2244/QD-DHBK#nd1#Điều 11, 1779/QD-DHBK#nd1#Điều 6
- BM25 (tiêu đề): 2244/QD-DHBK#nd1#Điều 9, 56/2026/TT-BGDDT#nd1#Điều 13, 8/2021/TT-BGDDT#nd1#Điều 10, 2244/QD-DHBK#nd1#Điều 10, 2244/QD-DHBK#nd1#Điều 11
- BM25 toàn văn: 2244/QD-DHBK#nd1#Điều 9, 56/2026/TT-BGDDT#nd1#Điều 13, 8/2021/TT-BGDDT#nd1#Điều 10, 2244/QD-DHBK#nd1#Điều 10, 2244/QD-DHBK#nd1#Điều 11
- Vector: 2244/QD-DHBK#nd1#Điều 11, 56/2026/TT-BGDDT#nd1#Điều 13, 8/2021/TT-BGDDT#nd1#Điều 10, 2367/QD-DHDN#nd1#Điều 4, 245/HD-DHDN#nd1#1
- Hybrid: 56/2026/TT-BGDDT#nd1#Điều 13, 2244/QD-DHBK#nd1#Điều 11, 8/2021/TT-BGDDT#nd1#Điều 10, 2244/QD-DHBK#nd1#Điều 9, 1779/QD-DHBK#nd1#Điều 6
- Hybrid + KG: 56/2026/TT-BGDDT#nd1#Điều 13, 2244/QD-DHBK#nd1#Điều 11, 8/2021/TT-BGDDT#nd1#Điều 10, 2244/QD-DHBK#nd1#Điều 9, 1779/QD-DHBK#nd1#Điều 6
- Hybrid + rerank: 8/2021/TT-BGDDT#nd1#Điều 10, 2244/QD-DHBK#nd1#Điều 11, 56/2026/TT-BGDDT#nd1#Điều 13, 1779/QD-DHBK#nd1#Điều 6, 3875/QD-DHBK#nd1#Điều 24

**S22_academic_warning** — Bao nhiêu điểm thì bị cảnh báo học tập hoặc buộc thôi học?

- Cypher viết tay: 2244/QD-DHBK#nd1#Điều 12, 56/2026/TT-BGDDT#nd1#Điều 14, 56/2026/TT-BGDDT#nd1#Điều 15, 2347/QD-DHBK#nd1#Điều 17, 1001/QD-DHBK#nd2#25
- Chatbot: 8/2021/TT-BGDDT#nd1#Điều 11, 56/2026/TT-BGDDT#nd1#Điều 14, 2244/QD-DHBK#nd1#Điều 12, 56/2026/TT-BGDDT#nd1#Điều 15, 29/QD-DHBK#nd1#Điều 4
- BM25 (tiêu đề): 1779/QD-DHBK#nd1#Điều 7, 3875/QD-DHBK#nd1#Điều 29, 8/2021/TT-BGDDT#nd1#Điều 11, 56/2026/TT-BGDDT#nd1#Điều 14, 2244/QD-DHBK#nd1#Điều 12
- BM25 toàn văn: 1779/QD-DHBK#nd1#Điều 7, 3875/QD-DHBK#nd1#Điều 29, 8/2021/TT-BGDDT#nd1#Điều 11, 56/2026/TT-BGDDT#nd1#Điều 14, 2244/QD-DHBK#nd1#Điều 12
- Vector: 2244/QD-DHBK#nd1#Điều 12, 8/2021/TT-BGDDT#nd1#Điều 11, 56/2026/TT-BGDDT#nd1#Điều 14, 2244/QD-DHBK#nd1#Điều 13, 56/2026/TT-BGDDT#nd1#Điều 15
- Hybrid: 8/2021/TT-BGDDT#nd1#Điều 11, 2244/QD-DHBK#nd1#Điều 12, 56/2026/TT-BGDDT#nd1#Điều 14, 1779/QD-DHBK#nd1#Điều 7, 56/2026/TT-BGDDT#nd1#Điều 15
- Hybrid + KG: 8/2021/TT-BGDDT#nd1#Điều 11, 2244/QD-DHBK#nd1#Điều 12, 56/2026/TT-BGDDT#nd1#Điều 14, 1779/QD-DHBK#nd1#Điều 7, 56/2026/TT-BGDDT#nd1#Điều 15
- Hybrid + rerank: 56/2026/TT-BGDDT#nd1#Điều 14, 8/2021/TT-BGDDT#nd1#Điều 11, 2244/QD-DHBK#nd1#Điều 12, 8/2021/TT-BGDDT#nd1#Điều 12, 56/2026/TT-BGDDT#nd1#Điều 15

**S23_valid_absence_procedure** — Nghỉ có lý do chính đáng thì làm thủ tục ở đâu?

- Cypher viết tay: 551/QD-DHDN#nd1#Điều 49, 551/QD-DHDN#nd1#49, 3604/QD-DHBK#nd1#Điều 13, 10/2016/TT-BGDDT#nd1#Điều 10, 1001/QD-DHBK#nd1#Điều 20
- Chatbot: 551/QD-DHDN#nd1#Điều 49, 551/QD-DHDN#nd1#49, 58/2010/QH12#Điều 13, 3604/QD-DHBK#nd1#Điều 13, 551/QD-DHDN#nd1#Điều 28
- BM25 (tiêu đề): 259/2026/ND-CP#Điều 54, 551/QD-DHDN#nd1#Điều 49, 551/QD-DHDN#nd1#49, 50/2022/ND-CP#Điều 4, 58/2010/QH12#Điều 13
- BM25 toàn văn: 259/2026/ND-CP#Điều 54, 551/QD-DHDN#nd1#Điều 49, 551/QD-DHDN#nd1#49, 50/2022/ND-CP#Điều 4, 58/2010/QH12#Điều 13
- Vector: 1214/QD-DHBK#nd1#Điều 40, 2244/QD-DHBK#nd1#Điều 18, 23/2021/TT-BGDDT#nd1#Điều 13, 1199/QD-DHBK#nd1#Điều 21, 8/2021/TT-BGDDT#nd1#Điều 15
- Hybrid: 551/QD-DHDN#nd1#49, 3604/QD-DHBK#nd1#Điều 13, 2244/QD-DHBK#nd1#Điều 18, 551/QD-DHDN#nd1#Điều 49, 1214/QD-DHBK#nd1#Điều 40
- Hybrid + KG: 551/QD-DHDN#nd1#49, 3604/QD-DHBK#nd1#Điều 13, 2244/QD-DHBK#nd1#Điều 18, 551/QD-DHDN#nd1#Điều 49, 1214/QD-DHBK#nd1#Điều 40
- Hybrid + rerank: 3604/QD-DHBK#nd1#Điều 13, 551/QD-DHDN#nd1#49, 551/QD-DHDN#nd1#Điều 49, 1214/QD-DHBK#nd1#Điều 40, 8/2021/TT-BGDDT#nd1#Điều 15

**S24_graduation_conditions** — Điều kiện để được xét công nhận tốt nghiệp là gì?

- Cypher viết tay: 2244/QD-DHBK#nd1#Điều 17, 56/2026/TT-BGDDT#nd1#Điều 17, 3875/QD-DHBK#nd1#Điều 23, 53/2026/TT-BGDDT#nd1#Điều 13, 1779/QD-DHBK#nd1#Điều 8
- Chatbot: 1841/QD-DHDN#nd1#Điều 4, 1214/QD-DHBK#nd1#Điều 29, 2244/QD-DHBK#nd1#Điều 17, 8/2021/TT-BGDDT#nd1#Điều 14, 56/2026/TT-BGDDT#nd1#Điều 17
- BM25 (tiêu đề): 2244/QD-DHBK#nd1#Điều 17, 23/2016/TT-BGDDT#Điều 13, 8/2021/TT-BGDDT#nd1#Điều 14, 56/2026/TT-BGDDT#nd1#Điều 17, 1779/QD-DHBK#nd1#Điều 8
- BM25 toàn văn: 2244/QD-DHBK#nd1#Điều 17, 23/2016/TT-BGDDT#Điều 13, 8/2021/TT-BGDDT#nd1#Điều 14, 56/2026/TT-BGDDT#nd1#Điều 17, 1779/QD-DHBK#nd1#Điều 8
- Vector: 2244/QD-DHBK#nd1#Điều 17, 56/2026/TT-BGDDT#nd1#Điều 17, 8/2021/TT-BGDDT#nd1#Điều 14, 1214/QD-DHBK#nd1#Điều 29, 23/2016/TT-BGDDT#Điều 13
- Hybrid: 2244/QD-DHBK#nd1#Điều 17, 56/2026/TT-BGDDT#nd1#Điều 17, 8/2021/TT-BGDDT#nd1#Điều 14, 23/2016/TT-BGDDT#Điều 13, 1214/QD-DHBK#nd1#Điều 29
- Hybrid + KG: 2244/QD-DHBK#nd1#Điều 17, 56/2026/TT-BGDDT#nd1#Điều 17, 8/2021/TT-BGDDT#nd1#Điều 14, 23/2016/TT-BGDDT#Điều 13, 1214/QD-DHBK#nd1#Điều 29
- Hybrid + rerank: 56/2026/TT-BGDDT#nd1#Điều 17, 2244/QD-DHBK#nd1#Điều 17, 8/2021/TT-BGDDT#nd1#Điều 14, 3875/QD-DHBK#nd1#Điều 23, 23/2021/TT-BGDDT#nd1#Điều 12

**S25_graduation_ranking** — Xếp hạng tốt nghiệp loại giỏi, xuất sắc cần bao nhiêu điểm?

- Cypher viết tay: 3875/QD-DHBK#nd1#Điều 24, 2858/QD-DHDN#nd1#3, 56/2026/TT-BGDDT#nd1#Điều 17, 2244/QD-DHBK#nd1#Điều 17
- Chatbot: 3875/QD-DHBK#nd1#Điều 24, 56/2026/TT-BGDDT#nd1#Điều 17, 5/2024/TT-BGDDT#Điều 3, 5/2024/TT-BGDDT#Điều 5, 5/2024/TT-BGDDT#Điều 4
- BM25 (tiêu đề): 3875/QD-DHBK#nd1#Điều 24, 56/2026/TT-BGDDT#nd1#Điều 17, 1478/QD-DHBK#nd1#IV, 1818/QD-BGDDT#nd1#Điều 19, 1818/QD-BGDDT#nd1#Điều 14
- BM25 toàn văn: 3875/QD-DHBK#nd1#Điều 24, 56/2026/TT-BGDDT#nd1#Điều 17, 1478/QD-DHBK#nd1#IV, 1818/QD-BGDDT#nd1#Điều 19, 3086/QD-BGDDT#nd1#Điều 13
- Vector: 3875/QD-DHBK#nd1#Điều 24, 16/2015/TT-BGDDT#nd1#Điều 9, 3758/QD-DHDN#nd1#Điều 9, 245/HD-DHDN#nd1#41, 8/2021/TT-BGDDT#nd1#Điều 10
- Hybrid: 3875/QD-DHBK#nd1#Điều 24, 56/2026/TT-BGDDT#nd1#Điều 17, 245/HD-DHDN#nd1#41, 3758/QD-DHDN#nd1#Điều 9, 2244/QD-DHBK#nd1#Điều 17
- Hybrid + KG: 3875/QD-DHBK#nd1#Điều 24, 56/2026/TT-BGDDT#nd1#Điều 17, 245/HD-DHDN#nd1#41, 3758/QD-DHDN#nd1#Điều 9, 2244/QD-DHBK#nd1#Điều 17
- Hybrid + rerank: 3875/QD-DHBK#nd1#Điều 24, 8/2021/TT-BGDDT#nd1#Điều 14, 56/2026/TT-BGDDT#nd1#Điều 17, 3758/QD-DHDN#nd1#Điều 9, 2367/QD-DHDN#nd1#Điều 7

**S26_foreign_language_exit** — Chuẩn đầu ra ngoại ngữ của sinh viên là gì?

- Cypher viết tay: 4511/QD-DHBK#nd1#Điều 3, 4511/QD-DHBK#nd1#Điều 6, 56/2026/TT-BGDDT#nd1#Điều 27, 4511/QD-DHBK#nd1#Điều 8, 1356/QD-DHDN#nd1#Điều 2
- Chatbot: 56/2026/TT-BGDDT#nd1#Điều 27, 4511/QD-DHBK#nd1#Điều 6, 1214/QD-DHBK#nd1#Điều 11, 4511/QD-DHBK#nd1#Điều 3, 53/2026/TT-BGDDT#nd1#Điều 4
- BM25 (tiêu đề): 4511/QD-DHBK#nd1#Điều 6, 4511/QD-DHBK#nd1#Điều 3, 1345/QD-DHBK#nd1#Điều 7, 4511/QD-DHBK#nd1#Điều 4, 27/2009/TT-BGDDT#nd1#Điều 5
- BM25 toàn văn: 4511/QD-DHBK#nd1#Điều 6, 4511/QD-DHBK#nd1#Điều 3, 1345/QD-DHBK#nd1#Điều 7, 4511/QD-DHBK#nd1#Điều 4, 27/2009/TT-BGDDT#nd1#Điều 5
- Vector: 4511/QD-DHBK#nd1#Điều 6, 4511/QD-DHBK#nd1#Điều 4, 1345/QD-DHBK#nd1#Điều 3, 4511/QD-DHBK#nd1#Điều 11, 1345/QD-DHBK#nd1#Điều 7
- Hybrid: 4511/QD-DHBK#nd1#Điều 6, 4511/QD-DHBK#nd1#Điều 4, 1345/QD-DHBK#nd1#Điều 7, 4511/QD-DHBK#nd1#Điều 3, 4511/QD-DHBK#nd1#Điều 10
- Hybrid + KG: 4511/QD-DHBK#nd1#Điều 6, 4511/QD-DHBK#nd1#Điều 4, 1345/QD-DHBK#nd1#Điều 7, 4511/QD-DHBK#nd1#Điều 3, 4511/QD-DHBK#nd1#Điều 10
- Hybrid + rerank: 4511/QD-DHBK#nd1#Điều 6, 4511/QD-DHBK#nd1#Điều 3, 4511/QD-DHBK#nd1#Điều 5, 4511/QD-DHBK#nd1#Điều 1, 4511/QD-DHBK#nd1#Điều 4

**S27_credit_load_limits** — Mỗi học kỳ được đăng ký tối thiểu và tối đa bao nhiêu tín chỉ?

- Cypher viết tay: 56/2026/TT-BGDDT#nd1#Điều 9, 53/2026/TT-BGDDT#nd1#Điều 4, 1214/QD-DHBK#nd1#Điều 42, 56/2026/TT-BGDDT#nd1#Điều 21, 3875/QD-DHBK#nd1#Điều 6
- Chatbot: 8/2021/TT-BGDDT#nd1#Điều 7, 2244/QD-DHBK#nd1#Điều 2, 56/2026/TT-BGDDT#nd1#Điều 9, 17/2021/TT-BGDDT#Điều 7, 3875/QD-DHBK#nd1#Điều 6
- BM25 (tiêu đề): 8/2021/TT-BGDDT#nd1#Điều 7, 1779/QD-DHBK#nd1#Điều 3, 56/2026/TT-BGDDT#nd1#Điều 9, 45/2019/QH14#Điều 91, 3240/QD-DHBK#nd1#Điều 2
- BM25 toàn văn: 8/2021/TT-BGDDT#nd1#Điều 7, 1779/QD-DHBK#nd1#Điều 3, 56/2026/TT-BGDDT#nd1#Điều 9, 45/2019/QH14#Điều 91, 3240/QD-DHBK#nd1#Điều 2
- Vector: 2244/QD-DHBK#nd1#Điều 7, 8/2021/TT-BGDDT#nd1#Điều 7, 2244/QD-DHBK#nd1#Điều 2, 56/2026/TT-BGDDT#nd1#Điều 9, 17/2021/TT-BGDDT#Điều 7
- Hybrid: 8/2021/TT-BGDDT#nd1#Điều 7, 2244/QD-DHBK#nd1#Điều 7, 56/2026/TT-BGDDT#nd1#Điều 9, 1779/QD-DHBK#nd1#Điều 3, 2244/QD-DHBK#nd1#Điều 2
- Hybrid + KG: 8/2021/TT-BGDDT#nd1#Điều 7, 2244/QD-DHBK#nd1#Điều 7, 56/2026/TT-BGDDT#nd1#Điều 9, 1779/QD-DHBK#nd1#Điều 3, 2244/QD-DHBK#nd1#Điều 2
- Hybrid + rerank: 3875/QD-DHBK#nd1#Điều 6, 3875/QD-DHBK#nd1#Điều 8, 8/2021/TT-BGDDT#nd1#Điều 7, 2244/QD-DHBK#nd1#Điều 12, 17/2021/TT-BGDDT#Điều 7

**S28_double_degree** — Điều kiện để học cùng lúc hai chương trình là gì?

- Cypher viết tay: 2244/QD-DHBK#nd1#Điều 21, 56/2026/TT-BGDDT#nd1#Điều 21, 1214/QD-DHBK#nd1#Điều 42, 4511/QD-DHBK#nd1#Điều 5, 10/2016/TT-BGDDT#nd1#Điều 5
- Chatbot: 8/2021/TT-BGDDT#nd1#Điều 18, 2244/QD-DHBK#nd1#Điều 21, 56/2026/TT-BGDDT#nd1#Điều 21, 1214/QD-DHBK#nd1#Điều 42, 10/2016/TT-BGDDT#nd1#Điều 5
- BM25 (tiêu đề): 8/2021/TT-BGDDT#nd1#Điều 18, 2244/QD-DHBK#nd1#Điều 21, 56/2026/TT-BGDDT#nd1#Điều 21, 1214/QD-DHBK#nd1#Điều 42, 56/2026/TT-BGDDT#nd1#Điều 22
- BM25 toàn văn: 8/2021/TT-BGDDT#nd1#Điều 18, 2244/QD-DHBK#nd1#Điều 21, 56/2026/TT-BGDDT#nd1#Điều 21, 1214/QD-DHBK#nd1#Điều 42, 56/2026/TT-BGDDT#nd1#Điều 22
- Vector: 2244/QD-DHBK#nd1#Điều 21, 1214/QD-DHBK#nd1#Điều 42, 56/2026/TT-BGDDT#nd1#Điều 21, 8/2021/TT-BGDDT#nd1#Điều 18, 1478/QD-DHDN#nd1#Điều 20
- Hybrid: 2244/QD-DHBK#nd1#Điều 21, 8/2021/TT-BGDDT#nd1#Điều 18, 1214/QD-DHBK#nd1#Điều 42, 56/2026/TT-BGDDT#nd1#Điều 21, 56/2026/TT-BGDDT#nd1#Điều 22
- Hybrid + KG: 2244/QD-DHBK#nd1#Điều 21, 8/2021/TT-BGDDT#nd1#Điều 18, 1214/QD-DHBK#nd1#Điều 42, 56/2026/TT-BGDDT#nd1#Điều 21, 56/2026/TT-BGDDT#nd1#Điều 22
- Hybrid + rerank: 8/2021/TT-BGDDT#nd1#Điều 18, 56/2026/TT-BGDDT#nd1#Điều 21, 1214/QD-DHBK#nd1#Điều 42, 2244/QD-DHBK#nd1#Điều 21, 1248/QD-DHDN#nd1#Điều 20

**S29_merit_scholarship** — Sinh viên được xét học bổng khuyến khích học tập như thế nào?

- Cypher viết tay: 3536/QD-DHBK#nd1#Điều 11, 84/2020/ND-CP#Điều 8, 28/VBHN-BGDDT#Điều 1, 28/VBHN-BGDDT#Điều 2, 2971/QD-DHBK#nd2#76
- Chatbot: 3536/QD-DHBK#nd1#Điều 11, 84/2020/ND-CP#Điều 8, 28/VBHN-BGDDT#Điều 1, 28/VBHN-BGDDT#Điều 2, 43/2019/QH14#Điều 85
- BM25 (tiêu đề): 84/2020/ND-CP#Điều 8, 28/VBHN-BGDDT#Điều 1, 28/VBHN-BGDDT#Điều 2, 3536/QD-DHBK#nd1#Điều 11, 1414/QD-DHBK#nd1#Điều 3
- BM25 toàn văn: 84/2020/ND-CP#Điều 8, 28/VBHN-BGDDT#Điều 1, 28/VBHN-BGDDT#Điều 2, 3536/QD-DHBK#nd1#Điều 11, 1414/QD-DHBK#nd1#Điều 3
- Vector: 84/2020/ND-CP#Điều 8, 28/VBHN-BGDDT#Điều 2, 28/VBHN-BGDDT#Điều 1, 1414/QD-DHBK#nd1#Điều 7, 1414/QD-DHBK#nd1#Điều 3
- Hybrid: 84/2020/ND-CP#Điều 8, 28/VBHN-BGDDT#Điều 1, 28/VBHN-BGDDT#Điều 2, 3536/QD-DHBK#nd1#Điều 11, 1414/QD-DHBK#nd1#Điều 3
- Hybrid + KG: 84/2020/ND-CP#Điều 8, 28/VBHN-BGDDT#Điều 1, 28/VBHN-BGDDT#Điều 2, 3536/QD-DHBK#nd1#Điều 11, 1414/QD-DHBK#nd1#Điều 3
- Hybrid + rerank: 28/VBHN-BGDDT#Điều 2, 84/2020/ND-CP#Điều 8, 1414/QD-DHBK#nd1#Điều 3, 28/VBHN-BGDDT#Điều 1, 2971/QD-DHBK#nd2#76

**S30_exam_impersonation** — Thi hộ hoặc nhờ người thi hộ bị xử lý kỷ luật thế nào?

- Cypher viết tay: 2367/QD-DHDN#nd1#Điều 8, 3875/QD-DHBK#nd1#Điều 33, 29/QD-DHBK#nd1#Điều 4, 56/2026/TT-BGDDT#nd1#Điều 24, 3707/QD-DHBK#Điều 1
- Chatbot: 8/2021/TT-BGDDT#nd1#Điều 20, 2367/QD-DHDN#nd1#Điều 8, 23/2021/TT-BGDDT#nd1#Điều 16, 3875/QD-DHBK#nd1#Điều 33, 56/2026/TT-BGDDT#nd1#Điều 24
- BM25 (tiêu đề): 1001/QD-DHBK#nd2#3, 973/QD-DHDN#nd1#5, 1001/QD-DHBK#nd2#2, 973/QD-DHDN#nd1#4, 2367/QD-DHDN#nd1#Điều 8
- BM25 toàn văn: 1001/QD-DHBK#nd2#3, 973/QD-DHDN#nd1#5, 1001/QD-DHBK#nd2#2, 973/QD-DHDN#nd1#4, 2367/QD-DHDN#nd1#Điều 8
- Vector: 1001/QD-DHBK#nd2#3, 1001/QD-DHBK#nd2#4, 1001/QD-DHBK#nd2#2, 1274/QD-DHBK#Điều 1, 8/2021/TT-BGDDT#nd1#Điều 20
- Hybrid: 1001/QD-DHBK#nd2#3, 1001/QD-DHBK#nd2#2, 973/QD-DHDN#nd1#5, 2367/QD-DHDN#nd1#Điều 8, 8/2021/TT-BGDDT#nd1#Điều 20
- Hybrid + KG: 1001/QD-DHBK#nd2#3, 1001/QD-DHBK#nd2#2, 973/QD-DHDN#nd1#5, 2367/QD-DHDN#nd1#Điều 8, 8/2021/TT-BGDDT#nd1#Điều 20
- Hybrid + rerank: 3875/QD-DHBK#nd1#Điều 33, 2367/QD-DHDN#nd1#Điều 8, 23/2021/TT-BGDDT#nd1#Điều 16, 8/2021/TT-BGDDT#nd1#Điều 20, 1001/QD-DHBK#nd2#3

**S31_tuition_exemption** — Đối tượng nào được miễn, giảm học phí?

- Cypher viết tay: 81/2021/ND-CP#Điều 15, 81/2021/ND-CP#Điều 16, 81/2021/ND-CP#Điều 20, 81/2021/ND-CP#Điều 19, 81/2021/ND-CP#Điều 21
- Chatbot: 81/2021/ND-CP#Điều 20, 9/2016/TTLT-BGDDT-BTC-BLDTBXH#Điều 6, 81/2021/ND-CP#Điều 21, 43/2019/QH14#Điều 85, 81/2021/ND-CP#Điều 19
- BM25 (tiêu đề): 81/2021/ND-CP#Điều 20, 81/2021/ND-CP#Điều 15, 81/2021/ND-CP#Điều 16, 81/2021/ND-CP#Điều 21, 9/2016/TTLT-BGDDT-BTC-BLDTBXH#Điều 6
- BM25 toàn văn: 81/2021/ND-CP#Điều 20, 81/2021/ND-CP#Điều 15, 81/2021/ND-CP#Điều 16, 81/2021/ND-CP#Điều 21, 9/2016/TTLT-BGDDT-BTC-BLDTBXH#Điều 6
- Vector: 81/2021/ND-CP#Điều 15, 9/2016/TTLT-BGDDT-BTC-BLDTBXH#Điều 4, 81/2021/ND-CP#Điều 20, 81/2021/ND-CP#Điều 16, 81/2021/ND-CP#Điều 19
- Hybrid: 81/2021/ND-CP#Điều 15, 81/2021/ND-CP#Điều 20, 81/2021/ND-CP#Điều 16, 81/2021/ND-CP#Điều 19, 43/2019/QH14#Điều 85
- Hybrid + KG: 81/2021/ND-CP#Điều 15, 81/2021/ND-CP#Điều 20, 81/2021/ND-CP#Điều 16, 81/2021/ND-CP#Điều 19, 43/2019/QH14#Điều 85
- Hybrid + rerank: 81/2021/ND-CP#Điều 15, 81/2021/ND-CP#Điều 16, 9/2016/TTLT-BGDDT-BTC-BLDTBXH#Điều 5, 81/2021/ND-CP#Điều 20, 43/2019/QH14#Điều 85

