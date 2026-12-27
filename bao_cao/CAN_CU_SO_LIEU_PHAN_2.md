# Căn cứ số liệu phần Dữ liệu (slide 16 đến 22)

Mỗi con số trên slide được ghi kèm cách tính, nguồn và cách kiểm lại. Đo lại ngày 27/12/2026.

```
python tools/kiem_tra/so_lieu_phan_2.py            # quy mô, slide 19, 20, 22; khoảng 1 phút
python tools/kiem_tra/ocr_gold.py cham             # CER
python data/eval/kiem_pdf_v4/tinh_sai_lech.py      # độ đúng so với ảnh PDF
python tools/kiem_tra/vet_quan_he.py --do          # độ phủ quan hệ bãi bỏ
```

## Công thức

| Chỉ số | Công thức | Dùng ở |
|---|---|---|
| CER, tỷ lệ lỗi ký tự | (S + D + I) / N. S, D, I là số ký tự bị thay, xoá, chèn; N là số ký tự bản chuẩn | Slide 18 |
| Tỷ lệ chữ có dấu | số chữ cái có dấu tiếng Việt / tổng số chữ cái | Slide 18, 20 |
| Tỷ lệ khớp, tỷ lệ đúng | số tệp đạt / tổng số tệp đo | Slide 19 |
| Tỷ lệ âm tiết sai | số âm tiết không thể có trong tiếng Việt / tổng số âm tiết, tính từng tệp rồi lấy trung vị | Slide 20 |
| Độ phủ | số quan hệ bắt đúng / số quan hệ trong đáp án | Slide 21 |

## Slide 16. Quy mô

| Con số | Cách có | Kiểm lại |
|---|---|---|
| 475 mục, 15 lỗi 404 | Đếm dòng và trạng thái tải trong `data/raw/metadata.csv` (12 MISSING, 3 BAD_LINK) | Khớp |
| 460 − 5 − 1 = 454 | 5 văn bản website gắn nhầm tệp, ghi ở commit `e08bc3f`; 1 tệp gốc hỏng, ghi ở `data/_loai_bo/VI_SAO_LOAI.md` | 454 tệp trong `text_final` và `json/v4` |
| Số văn bản theo năm, theo loại | Đếm `issueDate`, `documentType` của 454 tệp JSON | Khớp từng cột |

## Slide 17. Pipeline

| Con số | Cách có | Kiểm lại |
|---|---|---|
| 501 tệp, 457 mã, 11.420 trang | Đếm và cộng số trang trong `data/manifest.jsonl` | Khớp |
| 287 tệp Gemma đọc lại | Số tệp trong `text_gemma_moi` ở commit `e08bc3f~1` | Khớp |
| 196 văn bản lấy bản Gemma | Kết quả bộ lọc năm điều kiện, ghi ở `data/clean/README.md` | Gần khớp: so nội dung thấy 192 văn bản gần bản Gemma hơn bản cũ |
| 14.362 đỉnh, 19.971 quan hệ | Đếm trên Neo4j | Khớp |

## Slide 18. Nhận dạng chữ

| Con số | Cách có | Kiểm lại |
|---|---|---|
| 27, 184, 290 tệp; 474/501 = 95% | Tỷ lệ chữ có dấu của năm trang đầu: từ 0,15 là tốt, dưới 0,15 là hỏng, không có chữ là bản scan | Trên máy còn 446 tệp: 25, 163, 258; phải OCR 94,4% |
| Điểm của 4 công cụ OCR | Đo trên 3 tệp, ghi ở `docs/PIPELINE_TU_DONG.md` mục 5 | Chưa đo lại, chỉ có ghi chép |
| CER 2,35% | 881 phép sửa / 37.473 ký tự, 20 trang ngẫu nhiên | Chạy lại ra đúng 2,35% |

20 trang là mẫu nhỏ: đủ để thấy kiểu lỗi, chưa đủ để coi là CER chính xác của toàn kho.

## Slide 19. Trước và sau từng bước

| Con số | Cách có |
|---|---|
| Người ký 113 → 285 trên 287 (39,4% → 99,3%) | Chương trình dò tên người ở khối ký, chạy trên hai bản của cùng 287 tệp. Đo việc tìm được tên, chưa đo tên đúng |
| Số hiệu 186 → 420 trên 446 (41,7% → 94,2%) | EasyOCR đọc lại trang 1 của mọi PDF còn trên máy, so phần đầu trang với metadata, trước và sau khi chuẩn hoá |
| Ngày 203 → 374 trên 446 (45,5% → 83,9%) | Như trên |
| RECITATION 78 → 10 → 0 | Đếm số chỗ bị chặn sau mỗi cách gửi, ghi ở commit `5a2f355` và `docs/recitation.md`. Chưa chạy lại |
| Số hiệu 344/351 = 98,0%; ngày 336/351 = 95,7% | So JSON của mô hình với đáp án đọc từ ảnh PDF. Chạy lại ra đúng kết quả |

Riêng văn bản của Trường và Đại học Đà Nẵng, nơi số hiệu viết tay, EasyOCR chỉ đọc khớp 31/191 (16,2%).
Văn bản cấp trên, số hiệu in sẵn, khớp 155/255 (60,8%).

Tỷ lệ khớp metadata sau chuẩn hoá cao vì giá trị được điền từ chính metadata. Muốn nói độ đúng thì dùng 98,0% và 95,7%.

## Slide 20. Làm sạch

| Con số | Cách có |
|---|---|
| 5.930, 1.856, 770 chỗ; 159 tệp | So kho trước và sau commit `ad3e512` (294 tệp đổi), đếm từng từ được sửa |
| 0,18% → 0,06% | Bộ kiểm âm tiết `am_tiet.py` chạy trên kho trước commit `ad3e512` (0,175%) và kho hiện tại (0,059%) |
| 12%, 85% | Ngưỡng do nhóm đặt trong `dung_ban_cuoi.py`. Văn bản thật thường có 18 đến 23% ký tự mang dấu |

## Slide 21. Trích xuất

| Con số | Cách có |
|---|---|
| 12.763 Điều, mục; 2.717 trích dẫn | Đếm trong 454 tệp JSON; cả 2.717 trích dẫn đều có câu gốc |
| 49% → 92% | 113/230 và 211/230 quan hệ bãi bỏ, trên 351 văn bản. Luật được chỉnh trên một phần của tập này |
| 19/2015/QH13 | Có trong bản mô hình trả về ở `data/eval/kiem_pdf_v4/goc` (0132, 0195, 0255, 0293, 0375), đã loại khỏi JSON cuối |

## Slide 22. Hiệu lực

45 trên 50 văn bản hết hiệu lực được suy từ quan hệ thay thế, bãi bỏ. Đếm theo số hiệu, nên một văn bản
đăng ở hai lĩnh vực chỉ tính một lần. Kết quả chỉ đúng trong phạm vi kho: văn bản bị thay bởi văn bản chưa có
trong kho sẽ không được phát hiện.

## Các con số đã thay

| Slide | Cũ | Mới | Lý do |
|---|---|---|---|
| 19 | Người ký 91% | 39,4% → 99,3% | Số cũ đo bằng bản cũ của chương trình dò tên, ghi ở commit `ddfe186` |
| 19 | 25,5% → 94,6%; 40,7% → 82,0% | 41,7% → 94,2%; 45,5% → 83,9% | Dữ liệu OCR lần đầu không còn, nên đo lại bằng EasyOCR trên 446 tệp |
| 20 | 4.211; 1.612; 714; 163 | 5.930; 1.856; 770; 159 | Số cũ chỉ có trong ghi chép, đếm lại từ lịch sử git ra số mới |
| 20 | 0,21% → 0,13% | 0,18% → 0,06% | Bộ kiểm âm tiết cũ đã mất, đo cả hai mốc bằng bộ hiện tại |
| 21 | 19/2015/QH13 → 76/2015/QH13 | loại trích dẫn | Hệ thống loại trích dẫn sai, không tự điền số đúng |
