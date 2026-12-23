# Sử dụng công cụ AI

Có hai loại sử dụng khác nhau:
1. **LLM là một thành phần của phương pháp** được đánh giá trong bài: DeepSeek V4 trong QLScout và các baseline.
2. **Công cụ AI hỗ trợ nhóm** khi nghiên cứu, lập trình và viết.

## 1. LLM trong phương pháp và thực nghiệm

| Mục | Nội dung |
|---|---|
| Mô hình | `deepseek-v4-flash` (mặc định), `deepseek-v4-pro` (phép kiểm `l7_strong`); temperature 0 |
| Vai trò trong QLScout | analyst, modeler, proposer: chỉ đề xuất atom và dạng giả thuyết; mọi atom phải khớp facts của bản vá, và mọi truy vấn chỉ được chấp nhận sau lượt chạy CodeQL thật trên hai phiên bản |
| Vai trò trong baseline | LLM-OneShot, LLM-Agent, LLM-Agent+Check và tầng 2 của QLScout+Agent: LLM viết truy vấn |
| Prompt | `code/qlscout/prompts/` |
| Số lượt gọi, token, chi phí | 78.285 lượt gọi, 149,21 USD cho toàn dự án ([Evidence/LLM_USAGE.md](Evidence/LLM_USAGE.md)) |
| Kiểm soát | tính đúng đối với bộ kiểm không phụ thuộc đầu ra của LLM (`prop:llm`, đã kiểm toán); cấu hình QLScout-NoLLM chạy không có LLM để đo vai trò của LLM (RQ4) |

## 2. Công cụ AI hỗ trợ nhóm

Ngay từ tuần 1, nhóm đã thống nhất dùng ba công cụ AI: **Claude Code, Codex và NotebookLM**. Trao đổi trong nhóm qua
Zalo và họp trên Microsoft Teams. Nguồn: slide báo cáo tiến độ tuần 1
([slides/progress/BaoCao_TienDo_Tuan1_Nhom3.pptx](slides/progress/BaoCao_TienDo_Tuan1_Nhom3.pptx), slide 2, mục "Công cụ
hỗ trợ & Môi trường làm việc"). Ngoài ba công cụ này, nhóm còn dùng LLM DeepSeek để sàng lọc tài liệu theo PRISMA.

Số trong cột "Giai đoạn" là giai đoạn ở [CONTRIBUTIONS.md](CONTRIBUTIONS.md) §1.

| Công cụ | Giai đoạn | Phạm vi sử dụng | Cách nhóm kiểm tra |
|---|---|---|---|
| NotebookLM | 2, 3, 4 | đọc và tóm tắt 4 bài được giao để chuẩn bị buổi phân tích và phản biện chéo (tuần 1); tra cứu nhanh nội dung các bài liên quan khi so sánh và xác định khoảng trống | đối chiếu với bản PDF gốc; số liệu trích từ QLCoder và IRIS được kiểm lại trên bản gốc; thảo luận và phản biện chéo trong buổi họp nhóm |
| DeepSeek (`deepseek-v4-flash`, qua API) | 3 | lọc theo tiêu đề và tóm tắt, và đọc toàn văn trong quy trình PRISMA, theo tiêu chí do nhóm đặt (`code/qlscout/experiments/literature/`) | mọi quyết định của LLM được lưu (`llm_screening.jsonl`, `fulltext.csv`); người kiểm và sửa 6 quyết định (`fulltext_overrides.csv`, `validation.csv`); tập kiểm 816 bản ghi đã chuẩn bị nhưng **chưa kiểm**, nên độ khớp giữa LLM và người chưa biết (tiểu luận §2.2) |
| Claude Code | 6–12, 14–16 | lập trình và gỡ lỗi mã QLScout, script thực nghiệm và thống kê; rà soát và sửa câu chữ bài báo, tiểu luận, slide; kiểm toán định lý và lập hồ sơ `Evidence/` (12/2026) | chạy unit test và test end-to-end; tái lập `stats.json` trùng từng byte; `Evidence/check_numbers.py` so các số của bảng RQ1, các bảng ablation, chi phí, cảnh báo và so sánh chọn lọc của bài báo, cùng các khẳng định chính, với tệp kết quả (119 kiểm tra, không phải mọi số trong tài liệu); đối chiếu từng chứng minh với mã nguồn (THEOREM_AUDIT); đọc chéo các chứng minh đã sửa (giai đoạn 13, biên bản ở THEOREM_AUDIT §1.3); kiểm tay mẫu kết quả của script đo nhãn (GROUND_TRUTH §3) |
| Codex | 7, 9, 11 | hỗ trợ lập trình: viết và sửa mã, script chạy thực nghiệm trên Kaggle | review mã và chạy test như trên |

AI không quyết định bài toán, khoảng trống nghiên cứu, RQ hay hướng phương pháp. Các nội dung này được chốt trong hai
buổi họp tuần 1 với đủ 7 thành viên.

## 3. Nguyên tắc nhóm áp dụng

- **Không đưa vào phần kết quả số liệu nào do AI sinh ra.** Mọi số liệu đến từ các tệp trong
  `code/qlscout/experiments/results/` ; các số chính được kiểm bằng `Evidence/check_numbers.py`.
- **Tài liệu tham khảo do AI gợi ý được kiểm** với DOI hoặc bản ghi arXiv trước khi đưa vào `refs.bib`
  (`paper/README.md`).
- **Chứng minh do AI hỗ trợ viết hoặc sửa phải được một thành viên đọc chéo** (biên bản ở THEOREM_AUDIT §1.3; ô trống nghĩa là chưa có ghi nhận).
- **Khóa API không được commit.** Lịch sử git đã được quét, không phát hiện khóa nào (17/12/2026).
