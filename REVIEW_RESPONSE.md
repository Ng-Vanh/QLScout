# Phản hồi đánh giá của thầy (DanhGia_NhomM4_QLScout)

Nhóm M4 chọn **Phương án 1**: sửa triệt để phần chữ, kiểm định thống kê trên log sẵn có, định vị bài theo
"reliable, explainable, cheap", chuyển so sánh với QLCoder sang "so với kết quả công bố", nêu trung thực giới hạn của
ground truth Python, hoàn thiện bài 10–12 trang, bản arXiv và gói artifact. Không có lượt chạy thực nghiệm mới nào
được dùng cho số liệu trong bài. Các việc cần thêm máy, kinh phí API hoặc người gán nhãn (**Phương án 2**) được đưa vào
[Research/BLUEPRINT.md](Research/BLUEPRINT.md).

Trạng thái: ✅ đã làm · ◐ làm một phần · ⏭ thuộc Phương án 2 · ☐ chưa làm (cần nhóm làm).
"Tiểu luận" là [paper/QLScout-M4.pdf](paper/QLScout-M4.pdf) (mã nguồn [paper/essay/](paper/essay/)); "bài báo" là
[paper/QLScout-submission.pdf](paper/QLScout-submission.pdf) (bản chính thức), bản dài
[paper/QLScout-arxiv.pdf](paper/QLScout-arxiv.pdf).

**Phản hồi mới nhất** (góp ý trước bản cuối, 23/12/2026) nằm ở [mục cuối](#tiếp-thu-góp-ý-trước-bản-cuối-23122026). Các mục trước
giữ nguyên trạng thái tại lúc viết, trừ đường dẫn.

## Kịch bản 1. Tài liệu, từ khóa và tìm thêm tài liệu

| Mức | Việc | Trạng thái | Ở đâu |
|---|---|---|---|
| P0 | Bảng từ khóa theo 4 nhóm và chuỗi truy vấn cho từng cơ sở dữ liệu | ✅ | Tiểu luận §2.2, Bảng `tab:keywords` (đoạn *Search protocol*) |
| P0 | Sơ đồ lọc kiểu PRISMA (số bài tìm được, sau lọc tiêu đề, sau đọc toàn văn) | ✅ | Tiểu luận §2.2, Hình `fig:prisma`: chạy thật 4 nhóm truy vấn trên OpenAlex (đã lập chỉ mục ACM DL, IEEE Xplore, USENIX) và arXiv, 1–13/12/2026: 7.208 bản ghi → loại 831 trùng và 2.843 theo luật tự động → lọc 3.534 theo tiêu đề và tóm tắt (LLM quyết định theo tiêu chí của nhóm; người kiểm và sửa 6 quyết định; tập kiểm 816 bản ghi chưa kiểm) → đọc toàn văn 103 → snowballing thêm 6 → **48 bài**. Script, truy vấn và mọi quyết định: [code/qlscout/experiments/literature/](code/qlscout/experiments/literature/) |
| P0 | Sửa [13] thành bản ICLR 2026 | ✅ | `wang2025qlcoder` (ICLR 2026) |
| P0 | Sửa tiêu đề [18] theo arXiv 2610.34928 | ✅ | `yi2026semweaver`: *Beyond compilation feedback: Refining vulnerability checkers with program-analysis evidence* |
| P0 | Tìm và lưu bản của [14] hoặc thay | ✅ | `irsan2026query`: arXiv 2609.10412, đủ danh sách tác giả |
| P0 | Thêm QLPro (arXiv 2506.23644) vào Bảng 2.1 và Mục 2.2.1 | ✅ | Tiểu luận §2.2.1, Bảng `tab:compare`; bài báo Bảng *Related approaches* |
| P1 | Lưu PDF các bài so sánh trực tiếp (MoCQ, SemWeaver, CQLLM, LLMDFA, MVP, Patch2QL) và README đối chiếu | ✅ (từ 23/12/2026 bài không có giấy phép chia sẻ chỉ còn liên kết) | [reference/](reference/) và [reference/README.md](reference/README.md) |
| P1 | Bổ sung các mảng: học từ bản vá; LLM kết hợp bộ kiểm; nhiễm dữ liệu; phương pháp thống kê trong SE | ✅ | Getafix; LLift, LLM-Modulo; Roberts et al.; Arcuri & Briand, Wohlin et al., McNemar, Wilson, Holm (tiểu luận §2.2, §4.10; bài báo *Related work*, *Threats*) |
| P1 | Các tài liệu gợi ý (QLPro, Getafix, LLift, LLM-Modulo, Ullah et al., Roberts et al., Arcuri & Briand, Wohlin et al.) | ✅ | Đã đọc bản gốc và trích dẫn; Roberts et al. trích theo arXiv vì chưa xác minh được nơi đăng ICLR |
| P2 | Tra các bài 2026 mới nhất về sinh truy vấn CodeQL và Semgrep bằng LLM | ✅ | Tìm kiếm PRISMA ở trên phủ tới 13/12/2026; các bài mới (VulFix2Rule, TyPatch, MoCQ bản CCS 2026...) đã vào tiểu luận §1, §2.2 và Chương 4 |

## Kịch bản 2. RQ, cách thực hiện và cấu trúc theo RQ

| Mức | Việc | Trạng thái | Ở đâu |
|---|---|---|---|
| P0 | Gom 6 RQ thành 4 RQ có giả thuyết, phép kiểm và tiêu chí bác bỏ | ◐ | Bài báo: 4 RQ (Reliability, Coverage, Generalization, Mechanism/LLM/cost), mỗi RQ gồm phương pháp, bảng có p và CI, quan sát, câu trả lời, mối đe dọa riêng. Tiểu luận: giữ 6 mục RQ để không xáo trộn chương, nhưng thêm bảng giả thuyết RH1a–RH6 (§1.2.4, `tab:hypotheses`) và bảng kết quả giả thuyết (§4.10, `tab:hyp-summary`) |
| P0 | McNemar chính xác (Holm) và Wilson CI cho mọi bảng chính | ✅ | Script [code/qlscout/experiments/stats_report.py](code/qlscout/experiments/stats_report.py), kết quả `results/stats.json`; số p và CI trong tiểu luận chương 4 và bài báo |
| P0 | Ground truth Python độc lập với diff, hai người gán nhãn, Cohen's kappa | ⏭ | Phương án 2 (P2.2). Hiện tại nêu rõ giới hạn: tiểu luận §4.2 và §4.10, bài báo Setup và *Threats*, README |
| P0 | Chạy lại QLCoder trên D-test-J60 với DeepSeek-V4-Flash và CodeQL 2.27.4, **hoặc** chuyển câu chữ sang "so với số đã công bố" | ✅ (cách thứ hai) | Mọi so sánh ghi "QLCoder (publ.)"; đoạn *Comparison with QLCoder* (tiểu luận §4.2), *Methods* (bài báo). Chạy lại là P2.1 |
| P0 | Chạy hai mô hình trên cùng tập CVE, 3 lần mỗi mô hình | ◐ | Đã so trên 25 CVE chung có sẵn (Flash 5/6/6, Pro 6/5/5, kết quả đa số trùng nhau) và nói rõ mẫu quá nhỏ (tiểu luận §4.7, bài báo RQ4). Chạy đủ là P2.5 |
| P1 | Ablation trên toàn D-QLC | ⏭ | P2.4. Hiện báo cáo trên 49 CVE với p sau Holm, nói rõ thành phần nào chưa có ý nghĩa thống kê |
| P1 | Chạy lại các ca từ chối do hết thời gian trên máy 16 lõi hoặc có cache | ⏭ | P2.3 |
| P1 | Tách kết quả theo năm CVE | ✅ | CVE năm 2025 so với các năm trước: 70,5 % so với 68,4 %, Fisher p = 0,86 (`stats.json`, khóa `by_cve_year`; tiểu luận §4.10; bài báo *Threats*). Tách theo đúng ngày cắt dữ liệu của DeepSeek-V4 là P2.6 |
| P2 | Đánh giá variant analysis trên fork và phiên bản khác | ☐ | Chưa làm (đã có X2c: chạy trên các ca khác cùng CWE) |
| — | Hệ quả 3.19 đối chiếu với dữ liệu, giải thích các ca vi phạm | ✅ | Tiểu luận §3.8.3 và §4.7: 3 CVE chỉ giải được khi có LLM (vi phạm A7), 5 CVE mất khi có LLM, đều do hết giờ (vi phạm A8) |
| — | Nêu việc chấm lại X2a Python và nguồn của X2c | ✅ | Tiểu luận §4.4 (chú thích Bảng 4.8); bài báo RQ3: 61 đơn vị chấm lại, X2c từ lần chạy đầu |
| — | Ghi rõ phiên bản CWE-Bench-Java và cách có 201 ca | ✅ | Tiểu luận §4.2; bài báo *Datasets*: `project_info.csv` của QLCoder commit `b879ac2`, 216 ca, trừ 14 ca dev và 1 ca smoke |
| — | Sửa diễn đạt quá mức | ✅ | "1,7 lần" thay cho "khoảng gấp đôi"; "+18,3 điểm %" thay cho "+36 %" |

## Kịch bản 3. Đóng góp khoa học và triết lý khoa học

| Mức | Việc | Trạng thái | Ở đâu |
|---|---|---|---|
| P0 | Mục *Research philosophy and methodology* khoảng một trang | ✅ | Tiểu luận §1.3.3 (năm nguyên tắc P1–P5 và định vị). Bài báo không có mục riêng vì giới hạn trang; phần mở đầu nêu định vị "reliable, explainable, cheap" |
| P0 | Phát biểu lại đóng góp thành 4 mục; "đúng đối với bộ kiểm"; tách hai tầng | ✅ | Tiểu luận §1.3.4 (C1–C4), Chương 5; bài báo phần mở đầu. "Correct independently of the LLM" đổi thành "correct with respect to the checker" ở mọi nơi |
| P0 | Bảng truy vết: đóng góp → hạn chế L → RQ → bảng bằng chứng | ✅ | Tiểu luận §1.3.4, Bảng `tab:trace` |
| P1 | Chuyển Chương 5 thành một bảng tổng hợp, bỏ lặp số liệu | ✅ | Tiểu luận Chương 5, Bảng `tab:contrib-summary` |

## Kịch bản 4. Bài báo hội nghị, tạp chí và arXiv

| Mức | Việc | Trạng thái | Ở đâu |
|---|---|---|---|
| P0 | Sửa các vấn đề tính hợp lệ ở phần kiểm tra số liệu | ✅ (trừ phần thuộc Phương án 2) | Như các dòng tương ứng ở Kịch bản 2 |
| P0 | Mục *Threats to Validity* (nội tại, cấu trúc, ngoại tại, kết luận thống kê) | ✅ | Tiểu luận §4.10; bài báo mục 7 |
| P0 | Bài 10–12 trang theo khuôn ACM; chứng minh ra phụ lục hoặc bản arXiv | ✅ | [paper/latex/](paper/latex/): bản `sigconf` 12 trang; bản arXiv 16 trang có chứng minh mọi kết quả; bản ISSTA 2027 đã lưu trữ ở [paper/archive/](paper/archive/). Dàn ý theo mẫu của review |
| P0 | LICENSE (MIT) | ✅ | [LICENSE](LICENSE) |
| P0 | Dockerfile cố định CodeQL 2.27.4 | ✅ | [code/Dockerfile](code/Dockerfile) |
| P0 | Gói tái lập nhỏ (5 CVE có sẵn database và facts) | ✅ | [code/repro/](code/repro/): 5 CVE (4 Java, 1 Python, 5 CWE khác nhau), script cài đặt và kiểm tra, kết quả mong đợi; file database 68 MB nằm ở GitHub Release |
| P0 | Bản lưu Zenodo có DOI | ☐ | Không làm ở đợt này. Đã có metadata [.zenodo.json](.zenodo.json) và [CITATION.cff](CITATION.cff); gói tái lập nằm ở GitHub Release `v1.0.0` kèm SHA-256 ([code/repro/SHA256SUMS](code/repro/SHA256SUMS)) |
| P0 | Sửa lỗi trình bày: mục lục, "Chứng minh.", "This thesis" | ✅ | Tiểu luận: References có trong mục lục; "Proof."; "This essay" |
| P1 | Nộp arXiv (cs.CR, cs.SE, cs.PL) bản dài có đủ chứng minh | ◐ | Bản dài đã sẵn sàng ([paper/QLScout-arxiv.pdf](paper/QLScout-arxiv.pdf)); nhóm chỉ nộp sau khi thống nhất với giảng viên |
| P1 | Chuẩn bị nộp artifact evaluation (Available, Functional, Reproduced) | ✅ | [ARTIFACT.md](ARTIFACT.md): mức 1 tính lại mọi kiểm định từ log (trùng từng byte với `stats.json`); mức 2 chạy QLScout trên 5 CVE; mức 3 chạy lại toàn bộ |
| P2 | GitHub Action sinh truy vấn hồi quy khi có commit sửa CVE | ☐ | Chưa làm |
| — | Nơi nộp | ☐ | chưa chốt, thống nhất với giảng viên trước ([Research/BLUEPRINT.md](Research/BLUEPRINT.md) §6) |

## Cấu trúc repo sau khi sửa

| Thư mục | Nội dung |
|---|---|
| `paper/` | tiểu luận đã sửa và mã LaTeX (`essay/`); bài báo (bản chính thức và bản arXiv) và mã LaTeX (`latex/`); xem [paper/README.md](paper/README.md) |
| `slides/` | slide bảo vệ đã sửa (`QLScout_defense_final.pptx` / `.pdf`) và mã sinh slide (`source/`) |
| `code/` | mã nguồn, dữ liệu, log kết quả, script thống kê, Dockerfile, gói tái lập |
| `reference/` | PDF các bài có giấy phép chia sẻ, liên kết các bài còn lại, README đối chiếu |
| `ARTIFACT.md`, `LICENSE`, `CITATION.cff`, `.zenodo.json` | gói artifact |
| `slides/progress/` | các slide báo cáo tiến độ (tuần 1, 2, 3, v2, v3), khôi phục từ lịch sử git |
| `Evidence/`, `Research/`, `INSTALL.md`, `REPRODUCE.md`, `CONTRIBUTIONS.md`, `AI_USAGE.md` | thêm theo thông báo IT5440 (phần dưới) |

## Tiếp thu thông báo IT5440 (nộp lần 3 và bản cuối)

Đối chiếu từng mục của thông báo ngày 16/12/2026 với repo.

### Yêu cầu riêng nhóm M4

"Kiểm toán các mệnh đề, định lý và chứng minh, làm rõ phạm vi bảo đảm, tính độc lập của nhãn tham chiếu và nguồn gốc số
liệu thực nghiệm."

| # | Yêu cầu | Trạng thái | Đã làm |
|---|---|---|---|
| M4.1 | Kiểm toán mệnh đề, định lý, chứng minh | ✅ | rà 20 kết quả của tiểu luận và Theorem 1 của bài báo, đối chiếu với mã. 5 kết quả sai hoặc không khớp cài đặt đã được sửa phát biểu và chứng minh ở mọi bản; thêm giả thiết A9 cho hai lựa chọn heuristic. Biên bản đọc chéo: THEOREM_AUDIT §1.3. [Evidence/THEOREM_AUDIT.md](Evidence/THEOREM_AUDIT.md) §1 |
| M4.2 | Phạm vi bảo đảm | ✅ | bảng "được bảo đảm / không được bảo đảm", trạng thái từng giả thiết; nêu rõ thí nghiệm bộ kiểm chỉ đo H2, H3, S1 (abstract và RQ1 đã sửa theo). THEOREM_AUDIT §2; tiểu luận §3.8.5 |
| M4.3 | Tính độc lập của nhãn tham chiếu | ◐ | **Đã làm:** lập luận vì sao dùng nhãn CWE-Bench-Java (nhãn QLCoder dùng để chấm) và vì sao ràng buộc H2, H3 thu hẹp không gian mà không bỏ nhiều nghiệm (GROUND_TRUTH §1, tiểu luận §4.2.1); đo trên 161 CVE: 77,7 % nhãn Java không phải test nằm trong vùng thay đổi; đối chiếu kết quả trên các CVE có nhãn ngoài vùng thay đổi (nhận định 2/4 ở bản trước đã rút lại ngày 24/12/2026, xem GROUND_TRUTH §3); so cách QLScout và QLCoder dùng nhãn; nhãn Python sinh từ bản vá nên mọi kết quả Python được ghi là thăm dò. **Còn lại (Phương án 2, P2.2):** nhãn độc lập với bản vá, chấm tách nhãn trong và ngoài vùng thay đổi, ablation bỏ ràng buộc chạm. [Evidence/GROUND_TRUTH.md](Evidence/GROUND_TRUTH.md) |
| M4.4 | Nguồn gốc số liệu | ✅ | nguồn gốc từng tệp kết quả (lệnh, đầu vào, SHA-256), cấu hình từng run; `check_numbers.py` so 122 số và khẳng định với tệp kết quả, tất cả khớp; chênh lệch QLScout+Agent so với QLCoder sửa từ +18,3 thành +18,2 điểm % (giá trị chính xác). [Evidence/PROVENANCE.md](Evidence/PROVENANCE.md) |

### Các sản phẩm theo mục 2 của thông báo

| Mục | Yêu cầu | Trạng thái | Ở đâu |
|---|---|---|---|
| 2.1 | Danh mục bài được giao và bổ sung; từ khóa, chiến lược tìm kiếm, tiêu chí chọn | ✅ | [reference/README.md](reference/README.md); PRISMA 2020 ([code/qlscout/experiments/literature/](code/qlscout/experiments/literature/)); tiểu luận §2.2 |
| 2.1 | Bảng so sánh công trình liên quan; Matrix of Novelty | ✅ | tiểu luận Bảng 2.1 (`tab:compare`); [reference/NOVELTY_MATRIX.md](reference/NOVELTY_MATRIX.md) |
| 2.1 | Tài liệu tham khảo có DOI hoặc đường dẫn kiểm chứng được | ✅ | mọi mục trong `refs.bib` và `reference.bib` có DOI hoặc URL đã kiểm |
| 2.2 | Bài báo tiếng Anh 10–12 trang, PDF, nguồn LaTeX, phụ lục chứng minh | ✅ | [paper/QLScout-submission.pdf](paper/QLScout-submission.pdf) (12 trang), [paper/QLScout-arxiv.pdf](paper/QLScout-arxiv.pdf) (có chứng minh), [paper/latex/](paper/latex/) |
| 2.2 | Không có số liệu minh họa hay kết quả chưa thực hiện trong phần kết quả | ✅ | các bảng chính và khẳng định chính được `check_numbers.py` kiểm với tệp kết quả (122/122) |
| 2.2 | Chưa tự đăng arXiv hay gửi hội nghị khi chưa thống nhất với giảng viên | ✅ | chưa đăng, chưa gửi; kế hoạch ở Research/BLUEPRINT.md §7 bắt đầu bằng bước thống nhất với giảng viên |
| 2.3 | Tiểu luận PDF và nguồn | ✅ | [paper/QLScout-M4.pdf](paper/QLScout-M4.pdf) (129 trang), [paper/essay/](paper/essay/) |
| 2.3 | Quá trình hình thành ý tưởng; lý thuyết; chứng minh, độ phức tạp, phản ví dụ | ✅ | tiểu luận Chương 1, Chương 3 (§3.8.4 độ phức tạp) |
| 2.3 | Kết quả thành công, kết quả âm, giả thuyết bị bác bỏ | ✅ | tiểu luận Chương 4 (§4.10, `tab:hyp-summary`) |
| 2.3 | Phân công và đóng góp từng thành viên | ✅ | tiểu luận §6.4 (`tab:members`, 16 giai đoạn và quản lý dự án); [CONTRIBUTIONS.md](CONTRIBUTIONS.md) |
| 2.3 | Sử dụng công cụ AI và cách kiểm tra | ✅ | tiểu luận §6.3 (`tab:ai-use`); [AI_USAGE.md](AI_USAGE.md): Claude Code, Codex, NotebookLM (thống nhất từ tuần 1) và DeepSeek cho sàng lọc tài liệu, kèm giai đoạn sử dụng và cách kiểm tra |
| 2.4 | Mã nguồn phương pháp và công cụ; phiên bản các phương pháp đối chứng | ✅ | [code/](code/); `experiments/baselines.py`; QLCoder commit `b879ac2` |
| 2.4 | INSTALL.md; cài thử trên máy khác | ✅ | [INSTALL.md](INSTALL.md); Kaggle (mọi thực nghiệm) và Mac: Level 1 trùng từng byte, 14/14 test, Level 2 chạy 5 CVE `--no-llm` từ bản phát hành v1.0.0, 5/5 như kỳ vọng |
| 2.4 | Dữ liệu, cấu hình, tham số, seed, phiên bản mô hình và công cụ; kết quả theo từng ca | ✅ | `code/qlscout/experiments/` (`configs.py`, `data/`, `results/`); [Evidence/PROVENANCE.md](Evidence/PROVENANCE.md) |
| 2.4 | Chương trình tính chỉ số, kiểm định, sinh lại bảng | ✅ | `stats_report.py` (tái lập `stats.json` trùng từng byte), `report.py` |
| 2.4 | REPRODUCE.md (ví dụ nhỏ, tính lại từ dữ liệu đã lưu, chạy lại toàn bộ) | ✅ | [REPRODUCE.md](REPRODUCE.md), [ARTIFACT.md](ARTIFACT.md), gói 5 CVE [code/repro/](code/repro/) |
| 2.4 | LLM: mô hình, cấu hình, prompt, số lượt gọi, chi phí; Live và Replay | ◐ | 78.285 lượt gọi, 149,21 USD ([Evidence/LLM_USAGE.md](Evidence/LLM_USAGE.md)); prompt ở `code/qlscout/prompts/`; có chế độ Live, **chưa có Replay** vì câu trả lời của LLM không được ghi lại (REPRODUCE.md); các số chính vẫn tính lại được từ kết quả đã lưu |
| 2.4 | Dữ liệu lớn có đường dẫn, phiên bản, SHA-256; không lộ khóa API | ✅ | GitHub Release `v1.0.0` và `code/repro/SHA256SUMS`; lịch sử git đã quét, chỉ có `.env.example` |
| 2.5 | Bảng khẳng định – bằng chứng theo mẫu | ✅ | [Evidence/CLAIMS.md](Evidence/CLAIMS.md) |
| 2.5 | Cỡ mẫu, tách tập dev và test, ground truth, xử lý timeout, CI, Holm, nhất quán số liệu | ✅ | [Evidence/STATISTICS_REVIEW.md](Evidence/STATISTICS_REVIEW.md), [Evidence/GROUND_TRUTH.md](Evidence/GROUND_TRUTH.md), `check_numbers.py` |
| 2.6 | Slide bảo vệ PDF và nguồn; nội dung demo; giữ slide tiến độ | ✅ | [slides/QLScout_defense_final.pdf](slides/QLScout_defense_final.pdf), [slides/source/](slides/source/), [slides/progress/](slides/progress/) |
| 2.7 | Research Blueprint đủ 7 mục, có thành viên tiếp tục | ✅ | [Research/BLUEPRINT.md](Research/BLUEPRINT.md); 5 thành viên tiếp tục: Nguyễn Việt Anh, Nguyễn Quang Huy, Trịnh Quốc Vương, Nguyễn Đình Hiếu, Lường Mạnh Tú |

### Tổ chức repo và chốt phiên bản (mục 4 của thông báo)

| Yêu cầu | Trạng thái | Ghi chú |
|---|---|---|
| README.md có đường dẫn trực tiếp đến từng sản phẩm | ✅ | [README.md](README.md), mục "Sản phẩm" |
| REVIEW_RESPONSE.md, CONTRIBUTIONS.md, AI_USAGE.md | ✅ | tệp này; [CONTRIBUTIONS.md](CONTRIBUTIONS.md); [AI_USAGE.md](AI_USAGE.md) |
| Tag `IT5440-R3-20261220` (23h00, 20/12/2026) | ✅ | đã có trên GitHub, trỏ tới commit `4cd43d9` |
| Tag `IT5440-FINAL-20261223` (bản cuối, 23h00, 24/12/2026) | ✅ | tạo sau lần sửa cuối ngày 24/12/2026 trên `main` (giữ đúng tên tag trong thông báo `IT5440_Thong_bao_KH.pdf`) |

## Tiếp thu góp ý trước bản cuối (23/12/2026)

Góp ý dựa trên commit `4cd43d9`. Mọi sửa đổi dùng dữ liệu có sẵn, không chạy thêm CodeQL và không gọi thêm mô hình.
Ngày 24/12/2026 nhóm lấy lại `result.json`, `gt.json` và SARIF từ output đã lưu của các job cuối cùng.

### Các vấn đề chính

| # | Góp ý | Trạng thái | Đã sửa |
|---|---|---|---|
| 1 | Abstract, README, FR3 viết như thể mọi truy vấn được chấp nhận đều có barrier đã kiểm nhân quả | ✅ | Sửa ở abstract, bài báo, README, tiểu luận (FR3, O2, C1), slide. Kết quả ghi rõ 16/52; mục Threats nêu rủi ro refactor. Success tách riêng từ output của run `main_llm`: có barrier 16/16, không có barrier 29/36 (Fisher p = 0,085); 5/7 false accept đúng là do code bị xóa hoặc chuyển chỗ (GROUND_TRUTH §3) |
| 2 | RH1a nói về precision nhưng kiểm định trên false accept | ✅ | Bảng so sánh khi được từ chối (bài báo `tab:selective`, tiểu luận §4.3.3, slide 18); RH1a tách hai phần; nêu rõ lợi thế nằm ở việc từ chối; trích El-Yaniv và Wiener |
| 3 | Tiêu chí Success viết "kết thúc", mã chấm "đi qua" | ✅ | Sửa GROUND_TRUTH, THEOREM_AUDIT §3, tiểu luận §4.2.1; bỏ hai lập luận "tiêu chí chặt hơn" và "không thiên vị". Đã mở SARIF của 7 false accept, CVE-2021-4178 và CVE-2025-1584 và viết lại lời giải thích. **Đính chính:** nhãn của hai CVE sau nằm trong ΔV, nên rút nhận định "đạt 2/4 khi nhãn ngoài ΔV"; CVE-2021-30181 lộ lỗi so ΔV theo tên lớp ẩn danh |
| 4 | Nhãn trùng vùng thay đổi | ✅ | Tách theo CVE: 29/34, 12/14, 2/2, 2/2 (`Evidence/scripts/label_strata.py`), ghi rõ mẫu nhỏ; hai ca "không nhãn nào" là do sai lệch dòng và đường dẫn trong nhãn |
| 5 | A8 không đủ cho rollback theo lô | ✅ | Phát biểu lại A8 ở tiểu luận, bài báo, bản arXiv, slide 13, THEOREM_AUDIT dòng 16 và §1.2.6 |
| 6 | Điều kiện (iii) của Proposition 3.8 không khớp mã | ✅ | Giới hạn 12 dùng chung cho nhóm, cắt 10 phép toán và 3 hằng số: tiểu luận, bài báo, bản arXiv, THEOREM_AUDIT dòng 8 |
| 7 | RH2: 34 = 34 | ✅ | Thêm CI theo cụm repo [−10,2; +9,6] điểm; nêu không đặt biên non-inferiority trước |
| 8 | Ba bản bài báo | ✅ | Bản 12 trang là bản chính thức; bản ISSTA chuyển vào `paper/archive/` |
| 9 | Tag | ✅ | Đã tạo tag `IT5440-FINAL-20261223` sau lần sửa cuối ngày 24/12/2026 trên `main` (theo tên trong thông báo) và gửi commit SHA cho giảng viên |
| 10 | Biên bản đọc chéo, phân công chạy thực nghiệm, thay đổi so với tuần 1 | ✅ | Đã có bảng ở THEOREM_AUDIT §1.3 và CONTRIBUTIONS §1.2–1.4; đã ghi người phát hiện lỗi, người đọc chéo và lý do đổi phân công; cả 7 thành viên đã đọc và xác nhận phân công ngày 24/12/2026. Nhóm không ghi riêng ai chạy tập nào. Đã ghi ngày đọc và ý kiến (19/12/2026; A8 và điều kiện (iii) của #8: 24/12/2026) |
| 11 | Số điện thoại, bài báo toàn văn | ✅ | Xóa số điện thoại ở slide tuần 1; 10 PDF không có giấy phép chia sẻ thay bằng liên kết. Hai nội dung này vẫn còn trong lịch sử git |

CI tính lại lệch so với góp ý tối đa 0,5 điểm do seed lấy mẫu; tài liệu dùng số của `stats.json` (seed 2026).

### Bài báo, slide và cách diễn đạt

| Góp ý | Trạng thái | Đã sửa |
|---|---|---|
| Abstract 200–250 từ | ✅ | 247 từ, đưa kết quả bộ kiểm lên trước |
| Kết quả bộ kiểm trước kết quả tìm kiếm | ✅ | RQ1 mở đầu bằng 30/42 → 34/37 (+20,5 điểm, CI [6,9; 34,7]); thêm so sánh 45 với 33 trên 52 CVE cùng PatchSig |
| CI theo cụm repo | ✅ | `stats_report.py` (`cluster_ci`); bài báo, tiểu luận, STATISTICS_REVIEW §5 |
| Risse và cộng sự, VulValidate | ✅ | trích ở Threats, chỉ để nêu rủi ro của nhãn lấy từ bản vá |
| H4 trong bảng ràng buộc | ✅ | "up in ⪯", kèm chứng minh |
| Số lượt chạy | ✅ | thống nhất 7.362 đơn vị log = 6.811 + 551 ([PROVENANCE](Evidence/PROVENANCE.md) §3) |
| check_numbers | ✅ | thêm ablation, chi phí, cảnh báo, so sánh chọn lọc |
| Slide | ✅ | 25 slide chính, 15 slide phụ lục; người trình bày từng slide ở phần ghi chú; "Tiểu luận học phần IT5440" |
