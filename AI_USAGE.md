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

| Công cụ | Phạm vi sử dụng | Cách nhóm kiểm tra |
|---|---|---|
| Claude Code | lập trình và gỡ lỗi mã QLScout, script thực nghiệm và thống kê; rà soát và sửa câu chữ bài báo, tiểu luận; kiểm toán định lý và lập hồ sơ `Evidence/` (12/2026) | chạy unit test và test end-to-end; tái lập `stats.json` trùng từng byte; `Evidence/check_numbers.py` so mọi số chính với tệp kết quả (116/116); đối chiếu từng chứng minh với mã nguồn (THEOREM_AUDIT); kiểm tay mẫu kết quả của script đo nhãn (GROUND_TRUTH §2) |
| Codex | hỗ trợ lập trình | review mã và chạy test như trên |
| NotebookLM | đọc và tóm tắt các bài báo được giao | đối chiếu với bản PDF gốc trong `reference/`; số liệu trích từ QLCoder và IRIS được kiểm lại trên bản gốc |

*Nhóm bổ sung: ai dùng công cụ nào cho phần việc nào, nếu khác bảng trên.*

## 3. Nguyên tắc nhóm áp dụng

- **Không đưa vào phần kết quả số liệu nào do AI sinh ra.** Mọi số liệu đến từ các tệp trong
  `code/qlscout/experiments/results/` và được kiểm bằng `Evidence/check_numbers.py`.
- **Tài liệu tham khảo do AI gợi ý được kiểm** với DOI hoặc bản ghi arXiv trước khi đưa vào `refs.bib`
  (`paper/README.md`).
- **Chứng minh do AI hỗ trợ viết hoặc sửa phải được một thành viên đọc chéo** (checklist A2; hạng mục này chưa hoàn
  thành).
- **Khóa API không được commit.** Lịch sử git đã được quét, không phát hiện khóa nào (17/12/2026).
