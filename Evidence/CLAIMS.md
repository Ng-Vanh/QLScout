# Bảng khẳng định – bằng chứng

Mỗi khẳng định của tiểu luận (E) và bài báo (P) được ghi kèm: bảng hoặc mục chứa nó, dữ liệu, chương trình sinh ra số
liệu, và trạng thái. Đường dẫn dữ liệu tính từ `code/qlscout/experiments/results/`. Cột "Trạng thái" dùng các giá trị
sau:
- **chứng minh**: có chứng minh, đã kiểm toán trong [THEOREM_AUDIT.md](THEOREM_AUDIT.md);
- **ủng hộ**: số liệu ủng hộ giả thuyết, đã kiểm bằng `Evidence/check_numbers.py`;
- **thăm dò**: số liệu không phải bằng chứng độc lập;
- **bác bỏ** hoặc **không chứng tỏ**: kết quả âm, vẫn được báo cáo.

## 1. Khẳng định lý thuyết

| STT | Khẳng định | Vị trí (E / P) | Giả thiết | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| T1 | Mọi truy vấn được chấp nhận đã chạy thật trên P⁻, P⁺ và thỏa H1–H5, S1, với mọi đầu ra của LLM | `prop:llm` / Thm. 1(b) | không | `exploit.verify` (đối chiếu mã) | chứng minh |
| T2 | RGX dừng trong giới hạn; incumbent chỉ tốt lên | `thm:termination`, `prop:anytime` / Thm. 1(a) | dừng khi không có giới hạn: không rollback bước chuyển χ | `search.py` | chứng minh |
| T3 | Truy vấn có nhãn H6 bất biến khi đổi tên định danh | `prop:rename` / Thm. 1(c) | 4 điều kiện về phép đổi tên và mô hình của bộ phân tích | thực nghiệm X2a (E2) | chứng minh, có điều kiện |
| T4 | Đầy đủ tương đối; số vòng lặp không phụ thuộc kích thước không gian | `thm:completeness`, `thm:rate` / Thm. 1(d) | A1 chính xác, A4–A9, C1–C6 | A7, A8 bị vi phạm trong thực nghiệm (E8) | chứng minh, có điều kiện |
| T5 | LLM chỉ ảnh hưởng tốc độ, không ảnh hưởng tính đúng hay điểm đến | `cor:llm` / sau Thm. 1 | như T1, T4 | E8 | đúng về tính đúng; sai về độ phủ khi A7, A8 bị vi phạm |

## 2. Khẳng định thực nghiệm

| STT | Khẳng định | Bảng (E / P) | Dữ liệu | Chương trình | Trạng thái |
|---|---|---|---|---|---|
| E1 | Trên D-QLC (Java), 86,5 % truy vấn QLScout chấp nhận là đúng, CI [75, 93]; các phương pháp luôn trả lời đạt 6–55 % | `tab:rq1` / `tab:rq1` | `report_results.json` (`rq1_matched`), `stats.json` (`wilson`) | `report.py`, `stats_report.py` | ủng hộ (RH1a) |
| E2 | Trên 49 CVE của D-test-J60: QLScout 93,8 % [72, 99], LLM-Agent 71,4 %; false accept 1 so với 12, p_H = 0,014 | `tab:rq1common` / `tab:rq1` | `report_results.json` (`rq1_common_agents`), `stats.json` (`rq_reliability`) | như trên | ủng hộ (RH1a) |
| E3 | Bộ kiểm H2, H3, S1 giảm false accept của agent từ 12 xuống 3, p_H = 0,035; không đo H4, H5 | `tab:rq1common` / `tab:rq1` | `stats.json` (`rq_reliability`) | `stats_report.py` | ủng hộ (RH1b), chỉ Java |
| E4 | QLScout+Agent giải 69,2 % CVE Java, so với 50,9 % theo số công bố của QLCoder; 41 % câu trả lời đến từ tìm kiếm | `tab:rq1`, `tab:h2h` / `tab:rq1` | `report_extras.json` (`hybrid_java`), `stats.json` (`rq_success_vs_qlcoder_and_agents`, `combination_stages`) | `report_extras.py`, `stats_report.py` | ủng hộ so với số công bố; so sánh trộn khác biệt về mô hình và phiên bản CodeQL |
| E5 | QLScout+Agent không giải nhiều hơn agent cùng mô hình có cùng bộ kiểm (34 = 34, p = 1) | `tab:rq1common` / `tab:hyp` | `stats.json` | `stats_report.py` | **không chứng tỏ** lợi ích về độ phủ (RH2) |
| E6 | QLScout một mình giải ít CVE hơn số công bố của QLCoder (45 so với 82 trên D-QLC) | `tab:rq1` / `tab:rq1` | `stats.json` | `stats_report.py` | kết quả âm, đã báo cáo |
| E7 | Nhãn H6 dự đoán bất biến khi đổi tên: 27/29 so với 3/11, Fisher p < 10⁻⁴ | `tab:g3` / `tab:g3` | `g3_final.json`, `stats.json` (`h6_renaming`) | `g3_report.py`, `stats_report.py` | ủng hộ (RH3) |
| E8 | Có LLM: thêm 12 CVE, mất 5 (p = 0,14); false accept 7 so với 8. 3 CVE chỉ giải được nhờ LLM (vi phạm A7); cả 5 CVE mất đều do hết giờ (vi phạm A8) | `tab:rq5` / §RQ4 | `stats.json` (`rq5_llm`) | `stats_report.py` | tính đúng giữ nguyên; dự đoán về độ phủ **bị bác bỏ** (RH4b) |
| E9 | Ablation: chỉ một vòng, không mở rộng (QLScout-OneShot, 2 so với 15, p_H = 0,004) và bỏ frontier (2 so với 13, p_H = 0,016) làm giảm số CVE giải được; bỏ H4, H5, S1 hoặc quy tắc pruning không khác biệt có ý nghĩa | `tab:rq4` / `tab:abl` | `stats.json` (`rq4_ablation`), `report_extras.json` (`abl_c*`) | `stats_report.py`, `report_extras.py` | ủng hộ 2/3 (RH4a); H4, H5 chưa được chứng tỏ |
| E10 | Ngân sách 10 lượt chạy mất khoảng một nửa số ca giải được (4 so với 13, p_H = 0,035) | `tab:x3` / §Cost | `stats.json` (`rq3_rq5_budget_roles`) | `stats_report.py` | ủng hộ tính anytime |
| E11 | Một ca giải được cần trung vị 11 lượt chạy CodeQL và 140k token (có LLM), so với 721k–730k token của agent | `tab:rq3` / `tab:cost` | `report_results.json` (`rq3_cost`) | `report.py` | ủng hộ |
| E12 | Lặp lại ổn định: 27/30 và 25/26 kết quả giống nhau qua 3 lần chạy | §4.7 / §RQ4 | `report_results.json` (`rq1_matched`, các run `l7_*`) | `report.py` | ủng hộ, cỡ mẫu nhỏ |
| E13 | Python: tìm kiếm chấp nhận 24 truy vấn, đều đúng; bộ kiểm giảm false accept của agent từ 13 xuống 4 (Fisher p = 0,031) | `tab:rq6` / `tab:py` | `report_results.json`, `stats.json` (`python_*`) | `report.py`, `stats_report.py` | **thăm dò**: nhãn Python suy ra từ bản vá (THEOREM_AUDIT §3.2) |
| E14 | Nhãn Java gắn với bản vá: 98,3 % dòng nhãn lấy từ commit sửa lỗi; 77,7 % nhãn không phải test nằm trong ΔV | [GROUND_TRUTH.md](GROUND_TRUTH.md) | QLCoder `fix_info.csv`, `Evidence/data/gt_overlap_java_*` | `Evidence/scripts/gt_overlap_java.py` | đã đo: phụ thuộc mạnh, không trùng hoàn toàn |

## 3. Số liệu thống nhất giữa các bản

`python Evidence/check_numbers.py` so bảng `tab:rq1` của P, bản ISSTA, E và slide, cùng 15 khẳng định chính, với giá
trị tính lại từ các tệp JSON. Kết quả ngày 17/12/2026 là 110/114 kiểm tra khớp. Cả 4 chỗ lệch là con số "+18,3 điểm
%", vốn là hiệu của hai số đã làm tròn; hiệu tính chính xác là 18,24 (xem [PROVENANCE.md](PROVENANCE.md) §5).
