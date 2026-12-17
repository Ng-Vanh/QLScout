# Kế hoạch hoàn thiện QLScout (Nhóm M4) cho lần nộp 3 và bản cuối cùng

Căn cứ: *Thông báo về việc hoàn thiện kết quả nghiên cứu tiểu luận… các nhóm KH*, IT5440, HK 2026.1.
Viết ngày 17/12/2026, trên nhánh `it5440-final`.

## 0. Mốc thời gian

| Thời điểm | Việc | Git tag |
|---|---|---|
| Thứ Năm 17/12 – Thứ Bảy 19/12 | Làm hết các việc P0 dưới đây | — |
| **Chủ nhật 20/12, 23h00** | **Nộp lần 3** | `IT5440-R3-20261220` |
| Thứ Hai 21/12 | Thầy gửi góp ý | — |
| Thứ Ba 22/12 – Thứ Tư 23/12 | Tiếp thu góp ý, cập nhật REVIEW_RESPONSE.md | — |
| **Thứ Tư 23/12, 23h00** | **Nộp bản cuối cùng** | `IT5440-FINAL-20261223` |
| Thứ Năm 24/12 – Thứ Sáu 25/12 | Tập bảo vệ, tập demo tái lập | — |
| **Sáng Thứ Bảy 26/12** | Bảo vệ và nghiệm thu công cụ | — |

Thang điểm (để ưu tiên): phương pháp, mô hình toán học và tính đúng **2,5**; thực nghiệm và kiểm định 1,5; công cụ và
tái lập 1,5; tổng quan và tính mới 1,0; bài toán và RQ 1,0; bài báo 1,0; bảo vệ cá nhân 1,0; truy vết bằng chứng 0,5.
Việc riêng của M4 (kiểm toán định lý, phạm vi bảo đảm, ground truth, nguồn gốc số liệu) đánh thẳng vào các mục nặng
điểm nhất, nên làm trước.

## 1. Hiện trạng so với yêu cầu

| Thành phần thông báo yêu cầu | Hiện có trong repo | Thiếu |
|---|---|---|
| README.md (đề tài, thành viên, kết quả chính, đường dẫn) | Có, có bảng thư mục | Danh sách thành viên, kết quả chính, đường dẫn tới Evidence/Research/CONTRIBUTIONS/AI_USAGE |
| Reference/ | `reference/` có PDF và README đối chiếu; PRISMA ở `code/qlscout/experiments/literature/` | **Matrix of Novelty**; bảng tổng hợp ở dạng markdown (đang nằm trong tiểu luận); danh mục có DOI/URL; đường dẫn tới chiến lược tìm kiếm |
| Paper/ | `paper/`: 3 bản PDF và LaTeX | Kiểm tra biên dịch sạch từ nguồn; bỏ file `.aux/.log` khỏi repo nếu có; số liệu khớp Evidence |
| Report/ | Tiểu luận `paper/QLScout-M4.pdf`, nguồn `paper/essay/` | Mục phân công đóng góp từng thành viên; mục sử dụng AI; mục quá trình hình thành ý tưởng; mục kết quả âm và giả thuyết bị bác bỏ (kiểm tra lại) |
| Code/ | `code/`, Dockerfile, `ARTIFACT.md`, `code/repro/`, release v1.0.0 | **INSTALL.md**, **REPRODUCE.md** (hiện nội dung nằm ở ARTIFACT.md và code/README.md); thông tin LLM: mô hình, phiên bản, cấu hình, prompt, **số lượt gọi, chi phí API**; chế độ **Replay**; cài thử trên máy khác |
| Evidence/ | Chưa có (`stats.json`, log nằm trong `code/.../results/`) | **Bảng đối chiếu khẳng định – bằng chứng**; nguồn gốc số liệu; các mục rà soát ở §2.5 |
| Presentation/ | `slides/` có bản final PDF + pptx + nguồn | **Các slide báo cáo tiến độ đã bị xóa** khỏi thư mục (còn trong git history) — thông báo yêu cầu giữ lại; kịch bản demo |
| Research/ | Chưa có (có lộ trình ISSTA ở `paper/latex/issta/README.md`) | **Research Blueprint** 7 mục |
| REVIEW_RESPONSE.md | Có (đánh giá trước) | Thêm phần cho các yêu cầu riêng của thông báo này và góp ý ngày 21/12 |
| CONTRIBUTIONS.md | Chưa có | Toàn bộ |
| AI_USAGE.md | Chưa có | Toàn bộ |
| Zenodo DOI | Chỉ có metadata | Tạo bản lưu, điền DOI (☐ từ đánh giá trước) |

Quyết định đề xuất về cấu trúc: thông báo **không bắt buộc đổi tên thư mục** nếu kho hợp lý. Giữ `code/`, `paper/`,
`reference/`, `slides/`; thêm `Evidence/`, `Research/`, `Report/` (chỉ chứa README trỏ tới tiểu luận, hoặc chuyển
tiểu luận sang đây — nhóm chọn); thêm `INSTALL.md`, `REPRODUCE.md`, `CONTRIBUTIONS.md`, `AI_USAGE.md` ở gốc. README gốc
có một bảng ánh xạ đúng 11 thành phần của thông báo sang đường dẫn thực.

## 2. Công việc riêng của M4 (ưu tiên cao nhất)

Thông báo §3: *"Kiểm toán các mệnh đề, định lý và chứng minh, làm rõ phạm vi bảo đảm, tính độc lập của nhãn tham chiếu
và nguồn gốc số liệu thực nghiệm."*

### R1. Kiểm toán mệnh đề, định lý và chứng minh

Phạm vi: 20 kết quả hình thức ở tiểu luận Chương 3 và 6 kết quả ở bài báo (`body.tex`), cộng chứng minh ở phụ lục bản
arXiv / ISSTA.

| Nhãn (tiểu luận) | Tên | Nhãn (tiểu luận) | Tên |
|---|---|---|---|
| `prop:union` | Exact union | `prop:useless` | Useless expansions |
| `cor:tensor` | Evidence tensor | `prop:anytime` | Anytime monotone improvement |
| `prop:closure` | Closure of the constraints | `prop:llm` | Correctness w.r.t. the checker, any LLM output |
| `cor:prune` | Safe pruning | `prop:rename` | Invariance under renaming |
| `prop:mechanism` | Trichotomy of fix mechanisms | `thm:termination` | Termination |
| `prop:pairs` | Single pairs suffice | `thm:completeness` | Relative completeness |
| `lem:barrier` | Structure of feasible barriers | `thm:rate` | Iterations independent of the size of the space |
| `prop:exact` | Exact minimal discriminators | `cor:blind` | Blind generators |
| `prop:convex` | Convexity and greedy extremality | `cor:llm` | Role of the LLM |
| `lem:noresidual` | No residual implies a solution | `prop:combination` | Properties of the combination |

Việc cần làm:

1. Lập `Evidence/THEOREM_AUDIT.md`, mỗi kết quả một dòng:
   phát biểu (tóm tắt) · giả thiết dùng (A1–A8, C1–C6, H1–H5) · chứng minh ở đâu (tiểu luận / arXiv / ISSTA) ·
   **loại bảo đảm**: (a) chứng minh cho thủ tục đã cài đặt, (b) chứng minh trên mô hình tensor (lý tưởng), (c) phụ
   thuộc giả thiết chưa kiểm chứng, (d) kiểm chứng bằng thực nghiệm ·
   người đọc lại · trạng thái (đúng / sửa phát biểu / sửa chứng minh / hạ xuống thành nhận xét).
2. Mỗi chứng minh do **một thành viên không viết nó** đọc lại từng bước; ghi lỗ hổng tìm được.
3. Đối chiếu ba nơi (tiểu luận, bài báo, phụ lục arXiv/ISSTA): cùng phát biểu, cùng giả thiết, cùng đánh số.
   Bài báo gộp nhiều kết quả (`Closure and safe pruning`, `Guarantees of RGX`) — ghi rõ ánh xạ.
4. Với mỗi giả thiết, tìm **phản ví dụ** khi giả thiết bị vi phạm. Đã biết:
   A1 (tính đơn điệu / hợp chính xác) chỉ xấp xỉ với bộ giải CodeQL; A7 (frontier bán kính 1 bước call graph);
   A8 (giới hạn thời gian) — 5 CVE mất khi có LLM do hết giờ; 3 CVE chỉ giải được khi có LLM (vi phạm A7).
   Đưa các phản ví dụ này vào báo cáo dưới dạng mục riêng, kèm CVE cụ thể.
5. Đo mức vi phạm A1 trên dữ liệu có sẵn (số ca residual `R_V` khác rỗng / số lần tensor và chạy thật bất đồng),
   nếu log có trường này; nếu không có, ghi rõ là chưa đo được.
6. Kiểm tra độ phức tạp đã nêu (nếu có) và `thm:rate` khớp với số vòng lặp đo được.

### R2. Làm rõ phạm vi bảo đảm

1. Thêm một bảng **"Được bảo đảm / Không được bảo đảm"** vào bài báo (mục Method hoặc Discussion), tiểu luận (cuối
   Chương 3) và một slide:
   - Bảo đảm: truy vấn được chấp nhận thỏa ràng buộc chấp nhận trên **hai phiên bản đã chạy thật** (đúng đối với bộ
     kiểm); bất biến với đầu ra LLM; dừng; đầy đủ tương đối (dưới A1, A4–A8, C1–C6).
   - Không bảo đảm: truy vấn đúng với lỗ hổng theo nghĩa ngữ nghĩa; không cảnh báo giả trên mã khác (variant analysis
     chưa đánh giá); đầy đủ khi A1/A7 vi phạm; kết quả khi hết giờ.
2. Rà mọi câu khẳng định trong abstract, intro, conclusion, slide: không có câu nào vượt phạm vi trên
   (tìm các từ: *guarantee, prove, correct, sound, complete, always, never*).

### R3. Tính độc lập của nhãn tham chiếu (ground truth)

1. Viết `Evidence/GROUND_TRUTH.md`:
   - Java: nhãn của CWE-Bench-Java (nguồn, commit `b879ac2`, cách gán nhãn của benchmark). Phân tích **mức phụ thuộc**:
     nhãn benchmark có được suy ra từ diff của bản vá không? Nếu có, nêu phần chồng lấp với vùng thay đổi dùng trong ràng
     buộc chấp nhận.
   - Python: luật (hàm không phải test bị bản vá sửa) **gần trùng** vùng dùng cho ràng buộc chấp nhận → precision Python
     **không phải bằng chứng độc lập**.
2. Định lượng chồng lấp: với từng CVE, tỉ lệ phương thức ground truth nằm trong vùng thay đổi (Java và Python), từ dữ
   liệu có sẵn (`code/qlscout/experiments/gt.py`, `gt_python_build.py`).
3. Hạ cấp khẳng định: các kết quả Python chuyển sang "phân tích thăm dò" trong bài, tiểu luận, slide, Evidence.
4. (Nếu kịp, tùy chọn) gán nhãn độc lập nhỏ: 2 thành viên gán nhãn mù cho ~20 CVE Python không nhìn đầu ra QLScout,
   tính Cohen's kappa; nếu không kịp, ghi trạng thái, việc còn thiếu, cách làm, thời hạn (theo yêu cầu ở thông báo §3,
   đoạn cuối) — đã có trong Phương án 2 (P2.2).

### R4. Nguồn gốc số liệu thực nghiệm

1. Viết `Evidence/PROVENANCE.md`: mỗi file kết quả (`kaggle_units.json`, `g3_units.json`, `report_results.json`,
   `report_extras.json`, `g3_final.json`, `phase0_report.json`, `stats.json`) ghi:
   sinh ra bởi lệnh nào · từ thư mục chạy nào · commit mã nguồn · cấu hình, seed · mô hình LLM và phiên bản · CodeQL 2.27.4 ·
   ngày chạy · máy chạy · SHA-256.
2. Bảng **số liệu trong bài → khóa trong `stats.json` / file kết quả → script**. Viết script nhỏ
   (`Evidence/check_numbers.py`) đọc các con số chính từ JSON và so với số trong `.tex` (tiểu luận, 3 bản bài báo) và
   slide; báo các chỗ lệch.
3. Ghi rõ các thư mục chạy 44 GB không phân phối: liệt kê tên, kích thước, SHA-256 của bản nén nếu có.
4. Phân biệt rõ trong mọi tài liệu: kết quả đã chạy · đã tái kiểm chứng (Level 1 khớp từng byte) · thăm dò · giả thuyết ·
   công việc dự kiến. Số của QLCoder/IRIS/CodeQL là **số công bố**, không chạy lại.

## 3. Công việc chung

### C1. Reference/
- [ ] Bảng tổng hợp và so sánh công trình (lấy Bảng 2.1 của tiểu luận, đưa ra `reference/RELATED_WORK.md`).
- [ ] **Matrix of Novelty** (`reference/NOVELTY_MATRIX.md`): hàng = công trình gần nhất (VulFix2Rule, QLCoder, MoCQ,
      SemWeaver, KNighter, Patch2QL, MVP/FIRE, IRIS, DNA, LLift, QLPro…); cột = kế thừa gì · hạn chế nào QLScout giải
      quyết · đóng góp mới của QLScout · bằng chứng (RQ/bảng).
- [ ] Từ khóa, chuỗi truy vấn, tiêu chí chọn (link tới `code/qlscout/experiments/literature/`).
- [ ] Danh mục tài liệu có DOI hoặc URL kiểm chứng được (kiểm `refs.bib`, `reference.bib`); ghi bản quyền.

### C2. Paper/
- [ ] Biên dịch lại cả 3 bản từ nguồn trên máy sạch; không cảnh báo tham chiếu hỏng.
- [ ] Có đủ: bài toán, RQ, related work, đóng góp, phương pháp, thiết kế thực nghiệm, kết quả, thảo luận, Threats to
      Validity, hướng phát triển.
- [ ] Không có số minh họa, kết quả dự phóng, kết quả chưa chạy trong phần Results.
- [ ] Thêm bảng phạm vi bảo đảm (R2) và chú thích ground truth (R3).
- [ ] Số liệu khớp `check_numbers.py` (R4).
- [ ] Chưa nộp arXiv / hội nghị khi chưa thống nhất với thầy (tác giả, nội dung, phương án công bố).

### C3. Report/ (tiểu luận)
- [ ] Mục quá trình hình thành ý tưởng và lựa chọn phương pháp (kiểm tra Chương 1/3 đã có chưa).
- [ ] Chứng minh, phân tích độ phức tạp, phản ví dụ, giới hạn áp dụng (từ R1).
- [ ] Mục kết quả âm, giả thuyết bị bác bỏ, vấn đề chưa giải quyết (gom từ `tab:hyp-summary`).
- [ ] Mục phân công và đóng góp từng thành viên (đồng bộ CONTRIBUTIONS.md).
- [ ] Mục sử dụng AI và cách kiểm tra (đồng bộ AI_USAGE.md).
- [ ] PDF + nguồn LaTeX biên dịch được.

### C4. Code/
- [ ] `INSTALL.md`: hệ điều hành đã thử, Python, CodeQL 2.27.4, JDK 17, thư viện và phiên bản (khóa phiên bản), Docker.
- [ ] `REPRODUCE.md`: (1) ví dụ nhỏ, (2) tính lại chỉ số từ dữ liệu đã lưu, (3) chạy lại toàn bộ — có thể tách từ
      ARTIFACT.md.
- [ ] **Cài thử trên máy khác** (máy của một thành viên khác, hoặc Docker sạch); ghi kết quả vào REPRODUCE.md.
- [ ] Thông tin LLM: mô hình, phiên bản, endpoint, nhiệt độ/tham số, prompt (`code/qlscout/prompts/`), **số lượt gọi và
      chi phí API** theo từng thực nghiệm (tính từ log nếu có, nếu không thì ghi ước lượng và cách ước lượng).
- [ ] Chế độ **Live / Replay**: Replay = tính lại số từ log đã lưu (Level 1 hiện có); nếu có thể, phát lại đầu ra LLM
      đã lưu cho 5 CVE của gói repro.
- [ ] Phương pháp đối chứng: phiên bản/commit QLCoder, IRIS, CodeQL; mã baseline (`baselines.py`).
- [ ] Seed, cấu hình (`params.json`, `configs.py`) nêu trong REPRODUCE.md.
- [ ] Script sinh lại bảng và hình của bài báo (kiểm tra có đủ cho mọi bảng/hình chưa).
- [ ] Dữ liệu lớn: GitHub Release v1.0.0 + Zenodo DOI + SHA-256 (`code/repro/SHA256SUMS`).
- [ ] Không có khóa API, mật khẩu (đã kiểm sơ bộ: chỉ có `.env.example`). Kiểm lại cả lịch sử git trước khi tag.
- [ ] Unit test chạy xanh.

### C5. Evidence/
- [ ] `Evidence/CLAIMS.md`: bảng theo mẫu (STT · khẳng định · bảng/hình · dữ liệu nguồn · chương trình tái lập ·
      trạng thái kiểm chứng), mỗi đóng góp C1–C4 và mỗi câu trả lời RQ1–RQ4 một dòng.
- [ ] Ghi rõ: đã kiểm chứng · thăm dò · chưa tái lập được · dự kiến.
- [ ] Rà soát: kích thước mẫu và đơn vị quan sát độc lập (CVE); tách dữ liệu phát triển / hiệu chỉnh / kiểm tra
      (14 ca dev, 1 ca smoke tách khỏi D-test-J); ground truth (R3); xử lý thiếu, timeout, lỗi hạ tầng, ca bị loại
      (timeout = thất bại); CI, độ lớn hiệu ứng, Holm; số liệu thống nhất giữa các phiên bản tài liệu (R4).
- [ ] `THEOREM_AUDIT.md`, `GROUND_TRUTH.md`, `PROVENANCE.md` (R1, R3, R4).

### C6. Presentation/
- [ ] Slide bảo vệ PDF + nguồn (đã có) — cập nhật theo R1–R4.
- [ ] **Khôi phục các slide tiến độ** (tuần 1, 2, 3, v1, v2, v3) từ lịch sử git vào `slides/progress/`.
- [ ] Slide/kịch bản demo: chạy QLScout trên 1 CVE của gói repro; tính lại 1 bảng chính từ log (Level 1).
- [ ] Slide hạn chế: 1 kết quả bất lợi, 1 phản ví dụ (vi phạm A1/A7/A8), 1 giới hạn ground truth.
- [ ] Slide phương án phát triển sau học phần.

### C7. Research/
- [ ] `Research/BLUEPRINT.md` đủ 7 mục: kết quả kế thừa · hạn chế khoa học · bài toán và RQ tiếp theo · phương pháp/mô
      hình dự kiến · thực nghiệm bổ sung (P2.1–P2.6: chạy lại QLCoder, ground truth Python độc lập, rerun timeout,
      ablation toàn D-QLC, 2 mô hình × 3 lần, cắt theo ngày dữ liệu huấn luyện; variant analysis) · nơi công bố
      (ISSTA 2027, hạn 11/01/2027) · kế hoạch và thành viên muốn tiếp tục.

### C8. Hồ sơ gốc
- [ ] `README.md`: thành viên, kết quả chính (3–5 số có CI), bảng ánh xạ 11 thành phần → đường dẫn.
- [ ] `CONTRIBUTIONS.md`: từng thành viên, phần việc, commit/tệp tương ứng — phải khớp thực tế (thầy chấm cá nhân).
- [ ] `AI_USAGE.md`: công cụ (LLM trong QLScout là đối tượng nghiên cứu; AI hỗ trợ viết/code/lọc tài liệu là công
      cụ), phạm vi, cách kiểm tra (vd. sàng lọc PRISMA: LLM đề xuất, tác giả quyết định).
- [ ] `REVIEW_RESPONSE.md`: thêm bảng cho các yêu cầu của thông báo này (R1–R4) và sau đó góp ý 21/12.
- [ ] Zenodo: tạo bản lưu, điền DOI vào `CITATION.cff`, `ARTIFACT.md`, README.

## 4. Lịch theo ngày (đề xuất)

| Ngày | Việc |
|---|---|
| Thứ Năm 17/12 | Chia việc; khởi tạo folder và file khung (Evidence, Research, CONTRIBUTIONS, AI_USAGE, INSTALL, REPRODUCE); khôi phục slide tiến độ |
| Thứ Sáu 18/12 | R1 đọc chứng minh chéo; R3 định lượng chồng lấp ground truth; R4 PROVENANCE + `check_numbers.py`; C1 Novelty Matrix |
| Thứ Bảy 19/12 | Sửa bài báo/tiểu luận theo R1–R4 (bảng phạm vi bảo đảm, hạ cấp Python); CLAIMS.md; INSTALL thử trên máy khác; LLM calls/cost |
| Chủ nhật 20/12 | Blueprint; README; slide; chạy checklist R3; merge vào `main`; tag `IT5440-R3-20261220`; gửi thông báo cho thầy trước 23h |
| Thứ Hai 21/12 | Nhận góp ý; chia việc |
| Thứ Ba 22/12 | Sửa theo góp ý; cập nhật REVIEW_RESPONSE.md |
| Thứ Tư 23/12 | Chạy checklist FINAL; tag `IT5440-FINAL-20261223`; gửi thông báo trước 23h |
| 24–25/12 | Tập bảo vệ (mỗi người trả lời được câu hỏi về phần mình và toàn bộ bài); tập demo trên máy sẽ dùng |

## 5. Phân công (điền tên)

| Mảng | Người phụ trách | Người đọc chéo |
|---|---|---|
| R1 Kiểm toán định lý, chứng minh | | |
| R2 Phạm vi bảo đảm (bài báo, tiểu luận, slide) | | |
| R3 Ground truth | | |
| R4 Nguồn gốc số liệu, `check_numbers.py`, Evidence | | |
| C1 Reference, Novelty Matrix | | |
| C4 INSTALL / REPRODUCE / cài thử máy khác / LLM cost | | |
| C6 Slide, demo | | |
| C7 Blueprint; C8 README, CONTRIBUTIONS, AI_USAGE, Zenodo | | |
| Nhóm trưởng: tag, kiểm tra cuối, gửi thông báo | | |

Checklist chi tiết để tick khi nộp: [CHECKLIST.md](CHECKLIST.md).
