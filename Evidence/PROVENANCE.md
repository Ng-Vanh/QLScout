# Nguồn gốc số liệu thực nghiệm

Tài liệu ghi lại mỗi số liệu trong tiểu luận, các bản bài báo và slide được sinh ra từ đâu. Bản tóm tắt nằm ở mục 4 của
[THEOREM_AUDIT.md](THEOREM_AUDIT.md).

## 1. Môi trường chung của mọi lượt chạy

| Thành phần | Giá trị | Nguồn |
|---|---|---|
| Bộ phân tích | CodeQL 2.27.4, chế độ `build-mode=none`, JDK 17 cho Java | `code/Dockerfile`, `ARTIFACT.md` |
| LLM | `deepseek-v4-flash`, temperature 0; `deepseek-v4-pro` cho `l7_strong` | `qlscout/agents/llm.py`, `experiments/configs.py` |
| Tham số tìm kiếm | `qlscout/params.json` (seed tìm kiếm 0, ngân sách B = 40, I = 8, `fp_budget` = 20) | tệp trong repo |
| Cấu hình từng lượt chạy | phần ghi đè tham số của mỗi run (bảng ở §2) | `experiments/configs.py` |
| Bộ dữ liệu | `code/qlscout/cases/*.json`; chọn D-test-J60 và D-test-P với seed 2026 | `experiments/datasets.py` |
| Nhãn tham chiếu Java | `fix_info.csv` của QLCoder, commit `b879ac2` | `eval.py` |
| Nhãn tham chiếu Python | `experiments/data/gt_python.csv` | `eval.py` |
| Hạ tầng | các job Kaggle, thu kết quả đến hết ngày 03/12/2026 | `results/README.md` |
| Ảnh chụp mã và kết quả | commit `59d4c0a` (03/12/2026, "Final results") | git |

## 2. Lượt chạy → phương pháp → cấu hình

Tên run là giá trị của trường `run` trong `kaggle_units.json`.

| Run | Tên trong bài | Cấu hình (so với mặc định) |
|---|---|---|
| `main_llm` | QLScout | mặc định |
| `main_nollm` | QLScout-NoLLM | không LLM |
| `b6` | QLScout-Min | `level_max=1`, `proposals_k=1`, `max_batch=1`, `use_frontier=false`, `use_hard_prune=false`, `descend=false`, `descend_exact=false` |
| `b1` | CodeQL-SE | bộ truy vấn security-extended của CodeQL |
| `b5` | PatchSig | chữ ký bản vá (xấp xỉ MVP/Patch2QL) |
| `b9` | LLM-OneShot | LLM viết truy vấn một lần |
| `b4` | LLM-Agent | agent LLM, không có bộ kiểm |
| `b10` | LLM-Agent+Check | agent LLM; bài nộp phải qua H2, H3, S1 |
| `b11` | QLScout-OneShot | `iterations=1`, `improve_rounds=0` |
| `b12` | QLScout+Agent | tầng 2 (agent có bộ kiểm) trên các ca `main_llm` từ chối |
| `abl_a1` | w/o Pruning | `use_hard_prune=false` |
| `abl_a2` | w/o Frontier | `use_frontier=false` |
| `abl_a3` | batch một ứng viên | `proposals_k=1`, `max_batch=1` |
| `abl_a6c` | w/o Descend | `descend=false`, `descend_exact=false` |
| `abl_a7l1` | chỉ tầng 1 | `level_max=1` |
| `abl_nobar2` | w/o barrier ghép | `use_composite_barrier=false`, `use_cmp_ops=false` |
| `abl_c1` … `abl_c4` | w/o H4, H5, S1, verify | `use_h4=false`; `use_h5=false`; `fp_budget=100000`; `use_verify=false` |
| `b7_s1` … `b7_s3` | bộ lập lịch ngẫu nhiên | `scheduler=random`, `seed=1..3` |
| `l2_analyst`, `l3_modeler`, `l4_proposer` | vai trò LLM | `llm_roles=…` |
| `l7_small_r*`, `l7_strong_r*` | lặp lại, đổi mô hình | 3 lần; `LLM_MODEL=deepseek-v4-pro` cho `strong` |
| `x3_b{10,20,80}_{nollm,llm}` | ngân sách | `budget=10, 20, 80` |

## 3. Tệp kết quả

Tất cả nằm trong `code/qlscout/experiments/results/`.

| Tệp | Lệnh sinh | Đầu vào | SHA-256 |
|---|---|---|---|
| `kaggle_units.json` | thu từ các job Kaggle (script điều phối không phân phối) | thư mục chạy | `d4c4b8d92fea64260076ed02e977dcea04d439d0d069f9767051a21815a809eb` |
| `report_results.json` | `python -m qlscout.experiments.report` | thư mục chạy, nhãn tham chiếu | `8d83c6b7ac50b0e3bcc42553008882bed5c6149805a39a3517f7f61bf73ba854` |
| `report_extras.json` | `python -m qlscout.experiments.report_extras` | thư mục chạy | `9df8d5e42336375ed4498c0cad39ea65edc247d46e2ab5b566d10a3f6045aee6` |
| `g3_units.json` | thu từ các job `w2-*`, `w9-*` | thư mục chạy | `8393a3b7b647c5149e6a932956b704687296d95a625dabf583cd8e17d5bac185` |
| `g3_final.json` | `python -m qlscout.experiments.g3_report` | `g3_units.json`, chấm lại Python X2a tại máy | `091047f4124c130f1a4b020e4176781fc785438bb23c6d6ac0315c851fd783b8` |
| `stats.json` | `python -m qlscout.experiments.stats_report` | `kaggle_units.json`, `report_results.json`, `g3_final.json`, số công bố của QLCoder | `9bfbc54ae3e1d9f51c74928ad8c9bb131e8430ee80f2abda29716289f89beb6b` |
| `phase0_report.json` | script điều phối Kaggle | các lượt `p0_*` trên tập dev | `fa27a3a3511f19ff3b72f67fb7af36d207b990862a2eb433e45355eefaecd975` |

### Số lượt chạy

Mọi tài liệu dùng một con số: **7.362 đơn vị trong log**.

| Nguồn | Đơn vị | Gồm |
|---|---:|---|
| `kaggle_units.json` | 6.811 | 6.254 lượt chạy một phương pháp trên một ca, 280 dựng database, 270 trích facts, 7 lệch mã |
| `g3_units.json` | 551 | phép kiểm khái quát X2a, X2b, X2c |
| Tổng | 7.362 | |

## 4. Từ tệp kết quả đến tài liệu

| Số liệu trong tài liệu | Khóa trong tệp kết quả |
|---|---|
| Bảng hiệu quả chính (tab:rq1 của P, E; slide T43) | `report_results.rq1_matched.*`, `report_results.rq1_common_agents.*`, `report_extras.hybrid_java`, `report_extras.j60_common` |
| Khoảng tin cậy Wilson | `stats.wilson` |
| Bộ kiểm cho agent (12 → 3, p_H = 0,035) | `stats.rq_reliability` |
| QLScout+Agent so với QLCoder (69,2 % và 50,9 %) | `stats.rq_success_vs_qlcoder_and_agents`, `stats.combination_stages` |
| Vai trò LLM (12 thêm, 5 mất, p = 0,14) | `stats.rq5_llm` |
| Ablation | `stats.rq4_ablation`, `report_results.rq4_ablation`, `report_extras.abl_c*` |
| Chi phí (số lượt chạy CodeQL, token trung vị) | `report_results.rq3_cost` |
| Ngân sách | `stats.rq3_rq5_budget_roles`, `report_results.rq3_budget` |
| Đổi tên định danh và H6 (93 % và 27 %) | `stats.h6_renaming`, `g3_final.json` |
| So sánh chọn lọc, truy vấn cả hai cùng chấp nhận | `stats.selective` |
| Khoảng tin cậy theo cụm repo | `stats.cluster_ci` |
| Truy vấn có barrier (16/52) | `report_results.rq2_quality.main_llm.with_barrier` |
| Success tách theo barrier (16/16 và 29/36), đường đi của 9 ca đã mở SARIF | `Evidence/data/accepted_queries.csv`, `sarif_review.json`, `barrier_split.json` (`Evidence/scripts/accepted_queries.py`); trích từ output của job cuối cùng của `main_llm`, tên job ghi ở từng dòng |
| Kết quả tách theo vị trí của nhãn | `Evidence/data/label_strata.json` (`Evidence/scripts/label_strata.py`) |
| Python | `report_results` (D-test-P), `stats.python_*` |

`Evidence/check_numbers.py` kiểm tự động phần lớn các số trên (§5).

## 5. Kiểm tra tự động

Lệnh `python Evidence/check_numbers.py` chạy từ gốc repo:
1. Tính lại bảng hiệu quả chính và khoảng tin cậy Wilson từ các tệp JSON.
2. So kết quả với bảng tab:rq1 của bài báo, tiểu luận và bảng T43 của slide, và với các bảng ablation, chi phí, cảnh báo, so
   sánh chọn lọc của bài báo.
3. Kiểm các khẳng định chính (gồm cả tiêu đề slide) trong abstract, phần mở đầu, kết luận và slide.

Kết quả lần chạy ngày 24/12/2026: **122/122 kiểm tra khớp**. Bản ISSTA đã lưu trữ (`paper/archive/`) không còn được kiểm.

## 6. Giới hạn của chuỗi nguồn gốc

| Giới hạn | Hệ quả |
|---|---|
| Trường `code_version` trong `kaggle_units.json` là mã băm do script điều phối ghi, không phải commit git; 3.107 trên 6.811 đơn vị để trống | không truy được từng đơn vị về một commit; phiên bản dùng chung là ảnh chụp `59d4c0a` |
| Script điều phối Kaggle không nằm trong repo | không tái tạo được `kaggle_units.json` và `phase0_report.json` từ thư mục chạy bằng script công khai |
| Thư mục chạy (khoảng 44 GB kèm database) không phân phối | `report_results.json`, `report_extras.json`, `g3_final.json` chỉ tái tạo được khi chạy lại toàn bộ |
| Tệp kết quả chỉ có token trung vị trên mỗi ca được chấp nhận (`report_results.rq3_cost`), không có tổng số lượt gọi LLM và chi phí API | chi phí API sẽ bổ sung từ tệp usage của nhà cung cấp |
| Số liệu QLCoder, IRIS, CodeQL là số đã công bố | so sánh trộn khác biệt về mô hình, phiên bản CodeQL và thời điểm chạy (đã nêu trong mục đe dọa tính hợp lệ) |
