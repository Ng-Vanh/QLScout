# Bảng đối chiếu khẳng định khoa học – bằng chứng

Bảng theo mẫu của thông báo IT5440 (mục 2.5).

**Ký hiệu:**
- E: tiểu luận; P: bài báo.
- Đường dẫn dữ liệu tính từ `code/qlscout/experiments/results/`; chương trình nằm trong `code/qlscout/experiments/`,
  trừ khi ghi khác.

**Trạng thái kiểm chứng:**

| Trạng thái | Nghĩa |
|---|---|
| **Đã kiểm chứng: tái lập** | kết quả đã thực hiện; số liệu được tính lại từ dữ liệu đã phát hành (`stats_report` trùng từng byte với `stats.json`) và khớp với tài liệu (`Evidence/check_numbers.py`) |
| **Đã kiểm chứng: chứng minh** | kết quả lý thuyết có chứng minh, đã kiểm toán và đối chiếu với mã ([THEOREM_AUDIT.md](THEOREM_AUDIT.md)) |
| **Đã thực hiện, chưa tái lập** | số liệu có trong tệp kết quả nhưng chỉ sinh lại được từ thư mục chạy (không phát hành) |
| **Thăm dò** | kết quả đã thực hiện nhưng không phải bằng chứng độc lập |
| **Chưa kiểm chứng** | giả thuyết hoặc công việc dự kiến |

## 1. Khẳng định lý thuyết

| STT | Khẳng định khoa học | Bảng/hình trong bài | Dữ liệu nguồn | Chương trình tái lập | Trạng thái kiểm chứng |
|---|---|---|---|---|---|
| 1 | Mọi truy vấn được chấp nhận đã chạy thật trên P⁻, P⁺ và thỏa H1–H5, S1, với mọi đầu ra của LLM; H4, H5 đúng hiển nhiên với truy vấn không có barrier (36/52 trên D-QLC) | E `prop:llm`; P Thm. 1(b) | — | đối chiếu `exploit.verify` | Đã kiểm chứng: chứng minh |
| 2 | RGX dừng trong giới hạn; incumbent chỉ tốt lên | E `thm:termination`, `prop:anytime`; P Thm. 1(a) | — | đối chiếu `search.py` | Đã kiểm chứng: chứng minh (dừng khi không giới hạn cần điều kiện không rollback bước chuyển χ) |
| 3 | Truy vấn có nhãn H6 bất biến khi đổi tên định danh | E `prop:rename`; P Thm. 1(c) | `g3_final.json` (khẳng định 10) | `generalize.py` | Đã kiểm chứng: chứng minh, có điều kiện |
| 4 | Đầy đủ tương đối; số vòng lặp không phụ thuộc kích thước không gian | E `thm:completeness`, `thm:rate`; P Thm. 1(d) | — | — | Đã kiểm chứng: chứng minh, có điều kiện (A1 chính xác, A4–A9); A7, A8 bị vi phạm trong thực nghiệm (khẳng định 11) |
| 5 | LLM chỉ ảnh hưởng tốc độ, không ảnh hưởng tính đúng hay điểm đến | E `cor:llm`; P sau Thm. 1 | `stats.json` (`rq5_llm`) | `stats_report.py` | Đúng về tính đúng; **bị bác bỏ** về độ phủ (khẳng định 11) |

Các chứng minh đã sửa (THEOREM_AUDIT §1.3) được Nguyễn Quang Huy và Nguyễn Việt Anh đọc chéo (Nguyễn Quang Huy có tham gia viết chứng minh); biên bản nằm ở
THEOREM_AUDIT §1.3. Điều kiện (iii) của #8 và giả thiết A8 của #16 được sửa thêm ngày 23/12/2026 và được đọc ngày 24/12/2026.

## 2. Khẳng định thực nghiệm

| STT | Khẳng định khoa học | Bảng/hình trong bài | Dữ liệu nguồn | Chương trình tái lập | Trạng thái kiểm chứng |
|---|---|---|---|---|---|
| 6 | Trên D-QLC (Java), 86,5 % [75, 93] truy vấn QLScout chấp nhận là đúng (45/52); CodeQL-SE (trả lời 159/159) 5,7 %, PatchSig (157/160) 55,4 %, LLM-OneShot (32/129) 43,8 %; trên 52 CVE cả QLScout và PatchSig cùng chấp nhận: 45 so với 33 đúng | E `tab:rq1`; P `tab:rq1` | `kaggle_units.json`, `report_results.json` (`rq1_matched`), `stats.json` (`wilson`) | `stats_report.py` | Đã kiểm chứng: tái lập |
| 7 | Trên 49 CVE: QLScout có ít false accept hơn LLM-Agent (1 so với 12, p_H = 0,014). Precision 15/16 (93,8 %) so với 30/42 (71,4 %), Fisher p = 0,087 | E `tab:rq1common`, `tab:selective`; P `tab:rq1`, `tab:selective` | `stats.json` (`rq_reliability`, `selective`) | `stats_report.py` | Đã kiểm chứng: tái lập phần false accept; phần precision cùng chiều, **chưa có ý nghĩa thống kê** |
| 8 | Bộ kiểm H2, H3, S1 giảm false accept của agent từ 12 xuống 3, p_H = 0,035, và tăng precision từ 30/42 lên 34/37 (+20,5 điểm, CI theo cụm repo [6,9; 34,7]) (thí nghiệm không đo H4, H5) | E `tab:rq1common`; P `tab:rq1` | `stats.json` (`rq_reliability`) | `stats_report.py` | Đã kiểm chứng: tái lập (Java) |
| 9 | QLScout+Agent giải 69,2 % CVE Java so với 50,9 % theo số công bố của QLCoder (+18,2 điểm %, CI theo cụm repo [9,4; 26,8]); 41 % câu trả lời đến từ tìm kiếm | E `tab:rq1`, `tab:h2h`; P `tab:rq1` | `report_extras.json` (`hybrid_java`), `stats.json` (`rq_success_vs_qlcoder_and_agents`, `combination_stages`) | `stats_report.py` | Đã kiểm chứng: tái lập; so sánh trộn khác biệt về mô hình và phiên bản CodeQL |
| 10 | Nhãn H6 dự đoán bất biến khi đổi tên: 27/29 so với 3/11, Fisher p < 10⁻⁴ | E `tab:g3`; P `tab:g3` | `g3_final.json`, `stats.json` (`h6_renaming`) | `g3_report.py`, `stats_report.py` | Đã kiểm chứng: tái lập kiểm định từ `g3_final.json`; bản thân `g3_final.json` thì đã thực hiện, chưa tái lập |
| 11 | Có LLM: thêm 12 CVE, mất 5 (p = 0,14); false accept 7 so với 8; 3 CVE chỉ giải được nhờ LLM (vi phạm A7); cả 5 CVE mất đều do hết giờ (vi phạm A8) | E `tab:rq5`; P §RQ4 | `stats.json` (`rq5_llm`) | `stats_report.py` | Đã kiểm chứng: tái lập; dự đoán về độ phủ **bị bác bỏ** |
| 12 | QLScout+Agent không giải nhiều hơn agent cùng mô hình có cùng bộ kiểm (34 = 34, p = 1; CI chênh lệch theo cụm repo [−10,2; +9,6] điểm, không đặt biên non-inferiority trước) | E `tab:rq1common`; P `tab:hyp` | `stats.json` | `stats_report.py` | Đã kiểm chứng: tái lập; giả thuyết về lợi ích độ phủ **không được ủng hộ** |
| 13 | QLScout một mình giải ít CVE hơn số công bố của QLCoder (45 so với 82 trên D-QLC) | E `tab:rq1`; P `tab:rq1` | `stats.json` | `stats_report.py` | Đã kiểm chứng: tái lập (kết quả âm) |
| 14 | Ablation: chỉ một vòng (2 so với 15, p_H = 0,004) và bỏ frontier (2 so với 13, p_H = 0,016) làm giảm số CVE giải được; bỏ H4, H5, S1 hoặc pruning không khác biệt đo được | E `tab:rq4`; P `tab:abl` | `stats.json` (`rq4_ablation`) | `stats_report.py` | Đã kiểm chứng: tái lập; tác dụng của H4, H5 chưa kiểm chứng (kiểm định không đủ độ phân giải, [STATISTICS_REVIEW.md](STATISTICS_REVIEW.md) §5) |
| 15 | Ngân sách 10 lượt chạy mất khoảng một nửa số ca giải được (4 so với 13, p_H = 0,035) | E `tab:x3`; P §Cost | `stats.json` (`rq3_rq5_budget_roles`) | `stats_report.py` | Đã kiểm chứng: tái lập |
| 16 | Lặp lại ổn định: 27/30 và 25/26 kết quả giống nhau qua 3 lần chạy | E §4.7; P §RQ4 | `report_results.json` (`rq5_models`, trường `stable`) | `report.py` (cần thư mục chạy); số ca giải được theo từng lần chạy có trong `stats.json` (`rq5_models`) | Đã thực hiện, chưa tái lập; cỡ mẫu nhỏ |
| 17 | Một ca giải được cần trung vị 11 lượt chạy CodeQL và 140k token (có LLM), so với 721k–730k token của agent | E `tab:rq3`; P `tab:cost` | `report_results.json` (`rq3_cost`) | `report.py` (cần thư mục chạy) | Đã thực hiện, chưa tái lập |
| 18 | Chi phí API của toàn dự án: 78.285 lượt gọi, 149,21 USD | — | tệp usage của DeepSeek | [LLM_USAGE.md](LLM_USAGE.md) | Đã kiểm chứng: chi phí tính lại từ đơn giá khớp với nhà cung cấp |
| 19 | Python: tìm kiếm chấp nhận 24 truy vấn, đều đúng; bộ kiểm giảm false accept của agent từ 13 xuống 4 (Fisher p = 0,031) | E `tab:rq6`; arXiv `tab:app-python` | `report_results.json`, `stats.json` (`python_*`) | `stats_report.py` | **Thăm dò**: nhãn Python suy ra từ bản vá ([GROUND_TRUTH.md](GROUND_TRUTH.md)) |
| 20 | Nhãn Java phụ thuộc bản vá: 98,3 % dòng nhãn lấy từ commit sửa lỗi; 77,7 % nhãn không phải test nằm trong ΔV | [GROUND_TRUTH.md](GROUND_TRUTH.md) | QLCoder `fix_info.csv`, `Evidence/data/gt_overlap_java_*` | `Evidence/scripts/gt_overlap_java.py` | Đã kiểm chứng: tái lập (161/161 CVE) |
| 20b | QLScout đúng 29/34 khi mọi nhãn trong ΔV, 12/14 khi một phần, 2/2 khi không nhãn nào (đo theo dòng; khi so theo tên, nhãn của cả 2 ca này nằm trong ΔV); mẫu quá nhỏ để kết luận | E `tab:strata`; P §Threats | `Evidence/data/label_strata.json` | `Evidence/scripts/label_strata.py` | Đã kiểm chứng: tái lập |
| 20c | Trên D-QLC, truy vấn có barrier đúng 16/16, không có barrier đúng 29/36 (Fisher p = 0,085); 5/7 false accept im lặng vì phương thức bị báo đã bị xóa hoặc chuyển chỗ | E §4.10; P §RQ1, §Threats | `Evidence/data/accepted_queries.csv`, `sarif_review.json` | `Evidence/scripts/accepted_queries.py` | Đã kiểm chứng: tái lập phần đếm; chênh lệch **chưa có ý nghĩa thống kê** |

## 3. Giả thuyết và công việc dự kiến

| STT | Nội dung | Trạng thái kiểm chứng | Kế hoạch |
|---|---|---|---|
| 21 | Độ chính xác của QLScout vẫn cao hơn agent không có bộ kiểm khi dùng nhãn độc lập với bản vá | Chưa kiểm chứng | P2.2, trước 20/04/2027 ([GROUND_TRUTH.md](GROUND_TRUTH.md) §4) |
| 22 | Khác biệt với QLCoder vẫn còn khi chạy lại QLCoder cùng mô hình và cùng phiên bản CodeQL | Chưa kiểm chứng | P2.1 ([Research/BLUEPRINT.md](../Research/BLUEPRINT.md)) |
| 23 | H4, H5 giảm false accept trên các CVE có cơ chế G | Chưa kiểm chứng | [Research/BLUEPRINT.md](../Research/BLUEPRINT.md), RQ-B |
| 24 | Độ lệch giữa tensor và lượt chạy thật (A1) nhỏ | Chưa kiểm chứng | cần ghi `E1_jaccard_old` trong các lượt chạy mới |

## 4. Số liệu thống nhất giữa các bản

`python Evidence/check_numbers.py` so bảng `tab:rq1` của P, E và slide, các bảng `tab:cost`, `tab:abl`, `tab:alerts`,
`tab:selective` của P và các khẳng định chính với giá trị tính lại từ các tệp JSON. Kết quả ngày 24/12/2026: 122/122 khớp.
