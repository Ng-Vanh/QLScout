# Tìm kiếm và sàng lọc tài liệu cho sơ đồ PRISMA

Thư mục này ghi lại việc tìm và lọc tài liệu cho Mục 2.2 của tiểu luận, theo sơ đồ PRISMA 2020. Mọi bước đều do script làm, trừ phần người kiểm tra (mục 3).

| Bước PRISMA | Ai làm | File |
|---|---|---|
| Identification: tìm trên OpenAlex và arXiv (cs.CR, cs.SE, cs.PL) | `search_auto.py` | `data/auto/` |
| Loại trùng, lọc bằng công cụ tự động (luật cố định) | `screen.py` | `data/screening/records.jsonl` |
| Lọc theo tiêu đề và tóm tắt: LLM quyết định; người mới kiểm 3 bản ghi trong `validation.csv` | `screen.py` (+ người) | `llm_screening.jsonl`, `validation.csv` |
| Đọc toàn văn: LLM quyết định 99/102, người quyết định 3 (`fulltext_overrides.csv`) | `review_fulltext.py` (+ người) | `fulltext.csv` |
| Đếm bản ghi A5 (không có toàn văn mở) khớp cụm từ cốt lõi G1–G3 | `closed_topic.py` | `closed_topic.json` |
| Snowballing (nhánh "other methods") | người | `snowball.csv` |
| Số liệu và hình sơ đồ | `screen.py` | `prisma.json`, `prisma.md`, `prisma_flow.tex` |

**Không tìm tay trên ACM DL và IEEE Xplore.** OpenAlex đã lập chỉ mục cả hai (lần tìm 1–13/12/2026 có 827 bản ghi DOI `10.1109` của IEEE và 263 bản ghi DOI `10.1145` của ACM). Bài nào còn thiếu được bổ sung qua snowballing từ QLCoder và IRIS.

## 1. Chạy

```
python -m qlscout.experiments.literature.search_auto      # tìm (đã chạy 1–13/12/2026)
python -m qlscout.experiments.literature.screen           # loại trùng, lọc, LLM, xuất số liệu PRISMA
```

`screen.py` chạy lại được bao nhiêu lần cũng được. Quyết định của LLM được lưu cache, và các cột do người điền không bị ghi đè. Sau mỗi lần điền file ở mục 3, chạy lại để cập nhật số liệu. Thêm `--no-llm` nếu chỉ muốn tính lại số mà không gọi LLM.

LLM dùng DeepSeek (`deepseek-v4-flash`), key `DEEPSEEK_API_KEY` trong `literature/.env` (hoặc `.env` của repo). Muốn đổi model thì đặt `LLM_MODEL`/`LLM_BASE_URL`.

## 2. Các bước tự động

1. **Loại trùng:** gộp các bản ghi có chung DOI, chung arXiv id (DOI `10.48550/arxiv.<id>` của OpenAlex), hoặc chung tiêu đề đã chuẩn hóa (ít nhất 30 ký tự).
2. **Công cụ tự động** (ô "marked as ineligible by automation tools"):
   - A1: không phải bài nghiên cứu (dataset, software, editorial, erratum…);
   - A2: lĩnh vực OpenAlex ngoài máy tính (không thuộc Computer Science, Engineering, Mathematics, Decision Sciences);
   - A3: xuất bản trước 2015;
   - A4: tiêu đề và tóm tắt không có từ nào về bảo mật hoặc phân tích chương trình.
3. **LLM lọc theo tiêu đề và tóm tắt** với tiêu chí của Mục 2.2:
   - Nhận khi thỏa cả hai: I1 tạo truy vấn hoặc checker phân tích tĩnh, đặc tả taint, hoặc detector từ bản vá; I2 có đánh giá trên lỗ hổng hoặc chương trình thật.
   - Loại theo E1 (không tạo ra phân tích như vậy) hoặc E2 (không có đánh giá).
   - LLM trả lời `unsure` khi tóm tắt không đủ để quyết định.

## 3. Phần người làm

Mở file CSV bằng Excel hoặc LibreOffice, chỉ điền các cột được nêu dưới đây, lưu lại dạng CSV rồi chạy lại `screen.py`.

**`validation.csv`: kiểm tra LLM.** Gồm mọi bài LLM `include` hoặc `unsure`, cộng với 10% (ít nhất 50) bài LLM `exclude` được chọn ngẫu nhiên với seed cố định. Với từng dòng, đọc tiêu đề và tóm tắt, rồi điền:
- `human_decision`: `include` hoặc `exclude`;
- `human_note`: ghi chú nếu cần.

Quyết định của người được dùng thay cho LLM. Bài `unsure` phải có người quyết định thì mới đi tiếp. Từ mẫu bài bị loại, script ước lượng số bài liên quan mà LLM bỏ sót, và tính Cohen's κ giữa LLM và người.

**`fulltext.csv`: đọc toàn văn** các bài qua bước lọc. Điền:
- `retrieved`: `yes` hoặc `no`;
- `decision`: `include` hoặc `exclude`;
- `reason`: lý do loại, dùng nhãn ngắn và thống nhất, ví dụ `E1 no analysis produced`, `E2 no evaluation`. Sơ đồ đếm theo từng nhãn.

**`snowball.csv`: snowballing.** Ghi các bài lấy từ danh sách trích dẫn của QLCoder và IRIS, hoặc từ các bài trích dẫn hai bài đó. Điền:
- `title`, `doi`;
- `found_via`, ví dụ `backward:QLCoder`;
- `retrieved`, `decision`, `reason`: như ở `fulltext.csv`.

Bài đã có trong kết quả tìm kiếm thì script tự bỏ qua, không đếm lại.

## 4. Kết quả

- `prisma.json`: mọi số liệu của sơ đồ, cùng luật lọc và độ đồng thuận.
- `prisma.md`: bản đọc được, dùng cho phần mô tả phương pháp.
- `prisma_flow.tex`: hình TikZ. Bản trong tiểu luận là `paper/essay/Figure/fig_prisma.tex` (chép từ file này), dùng bằng `\input{Figure/fig_prisma}` ở Mục 2.2.

Chưa sửa tiểu luận cho tới khi xong mục 3. Khi sửa, đoạn "Search protocol" ở Mục 2.2 phải nêu đúng nguồn đã dùng (OpenAlex, arXiv, snowballing), việc LLM hỗ trợ sàng lọc kèm kiểm tra của người, và các luật A1–A4.

## Các file

| File | Nội dung |
|---|---|
| `queries.json` | chuỗi truy vấn của 4 nhóm cho OpenAlex và arXiv, khoảng thời gian |
| `search_auto.py` | tìm tự động trên OpenAlex và arXiv |
| `screen.py` | loại trùng, lọc tự động, lọc bằng LLM, gộp phần người làm, xuất số liệu PRISMA |
| `data/auto/` | kết quả tìm (chạy 1–13/12/2026): `openalex_<nhóm>.jsonl`, `arxiv_<nhóm>.jsonl`, `counts.json` |
| `data/screening/` | file sàng lọc và kết quả PRISMA (mục 3, 4) |
