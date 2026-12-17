# Checklist nộp bài — QLScout (M4)

Dùng cho cả hai lần: **R3** (tag `IT5440-R3-20261220`, 23h00 Chủ nhật 20/12) và **FINAL** (tag
`IT5440-FINAL-20261223`, 23h00 Thứ Tư 23/12). Tick cột tương ứng. Chi tiết từng việc: [PLAN.md](PLAN.md).

## A. Yêu cầu riêng của M4

| # | Mục | R3 | FINAL |
|---|---|---|---|
| A1 | `Evidence/THEOREM_AUDIT.md`: đủ 20 kết quả của tiểu luận + 6 của bài báo, mỗi kết quả có giả thiết, nơi chứng minh, loại bảo đảm, người đọc chéo, trạng thái | ✅ | ☐ |
| A2 | Mỗi chứng minh đã được một người không viết nó đọc lại; lỗi tìm được đã sửa ở cả tiểu luận, bài báo, phụ lục | ◐ Claude đã đọc lại, cần thành viên đọc chéo | ☐ |
| A3 | Phát biểu, giả thiết, đánh số định lý thống nhất giữa tiểu luận, bài báo, bản arXiv, bản ISSTA | ✅ | ☐ |
| A4 | Phản ví dụ khi vi phạm giả thiết (A1, A7, A8) có CVE cụ thể, nằm trong tiểu luận và slide | ◐ thiếu slide | ☐ |
| A5 | Bảng "được bảo đảm / không được bảo đảm" có trong bài báo, tiểu luận, slide | ◐ có trong tiểu luận (§3.8.4) và bài báo; thiếu slide | ☐ |
| A6 | Không câu nào trong abstract, intro, conclusion, slide vượt phạm vi bảo đảm (đã rà *guarantee, prove, correct, sound, complete*) | ✅ | ☐ |
| A7 | `Evidence/GROUND_TRUTH.md`: nguồn nhãn Java và Python, mức chồng lấp với vùng thay đổi đã định lượng | ✅ | ☐ |
| A8 | Kết quả Python được ghi là thăm dò ở mọi tài liệu | ◐ còn bản ISSTA | ☐ |
| A9 | Gán nhãn độc lập: đã làm (kappa) **hoặc** ghi rõ trạng thái, việc thiếu, cách làm, thời hạn | ◐ có trạng thái, cách làm, thời hạn (Phương án 2, trước 20/04/2027) | ☐ |
| A10 | `Evidence/PROVENANCE.md`: mỗi file kết quả có lệnh sinh, commit, cấu hình, seed, mô hình, ngày, SHA-256 | ◐ `code_version` không phải commit git | ☐ |
| A11 | `check_numbers.py` chạy không báo lệch giữa JSON và tiểu luận, 3 bản bài báo, slide | ✅ 116/116 | ☐ |

## B. Sản phẩm trên GitHub

| # | Mục | R3 | FINAL |
|---|---|---|---|
| B1 | **Reference**: danh mục bài được giao + bổ sung; từ khóa, chiến lược tìm, tiêu chí chọn (PRISMA) | ☐ | ☐ |
| B2 | **Reference**: bảng tổng hợp so sánh công trình liên quan | ☐ | ☐ |
| B3 | **Reference**: Matrix of Novelty (kế thừa / hạn chế giải quyết / đóng góp mới) | ✅ `reference/NOVELTY_MATRIX.md` | ☐ |
| B4 | **Reference**: mọi tài liệu có DOI hoặc URL; chia sẻ toàn văn đúng quyền | ☐ | ☐ |
| B5 | **Paper**: PDF tiếng Anh 10–12 trang, đủ mục (bài toán, RQ, related work, đóng góp, phương pháp, thiết kế TN, kết quả, thảo luận, Threats, hướng phát triển) | ☐ | ☐ |
| B6 | **Paper**: nguồn LaTeX, bib, hình, bảng biên dịch được trên máy sạch; phụ lục chứng minh | ☐ | ☐ |
| B7 | **Paper**: không số minh họa, dự phóng, kết quả chưa chạy trong Results | ☐ | ☐ |
| B8 | **Report**: PDF + nguồn; quá trình hình thành ý tưởng; lý thuyết, chứng minh, độ phức tạp, phản ví dụ | ☐ | ☐ |
| B9 | **Report**: kết quả âm, giả thuyết bị bác bỏ, vấn đề chưa giải quyết | ☐ | ☐ |
| B10 | **Report**: phân công từng thành viên; sử dụng AI và cách kiểm tra | ◐ CONTRIBUTIONS, AI_USAGE có; chưa đưa vào tiểu luận, bảng phân công chờ nhóm điền | ☐ |
| B11 | **Code**: mã nguồn đầy đủ; phiên bản/mã phương pháp đối chứng (QLCoder `b879ac2`, IRIS, CodeQL) | ☐ | ☐ |
| B12 | **Code**: `INSTALL.md` có phiên bản thư viện; **đã cài thử trên máy khác** (ghi máy, OS, kết quả) | ✅ Kaggle; Mac Level 1 (17/12) và Level 2 (11/12, 5/5) | ☐ |
| B13 | **Code**: dữ liệu đầu vào, cấu hình, tham số, seed, phiên bản mô hình và công cụ | ☐ | ☐ |
| B14 | **Code**: log thực nghiệm, kết quả từng CVE, dữ liệu trung gian | ☐ | ☐ |
| B15 | **Code**: script tính chỉ số, kiểm định, sinh lại bảng/hình của bài | ☐ | ☐ |
| B16 | **Code**: `REPRODUCE.md` — ví dụ nhỏ; tính lại từ dữ liệu đã lưu; chạy lại toàn bộ | ◐ chưa có Replay LLM | ☐ |
| B17 | **Code**: LLM — mô hình, phiên bản, cấu hình, prompt, số lượt gọi, chi phí API; chế độ Live và Replay | ◐ có mô hình, cấu hình, prompt, số lượt gọi, chi phí; chưa có Replay | ☐ |
| B18 | **Code**: dữ liệu lớn trên Release/Zenodo với phiên bản và SHA-256; DOI Zenodo đã điền | ☐ | ☐ |
| B19 | **Code**: không khóa API, mật khẩu, dữ liệu không được công khai (kể cả lịch sử git) | ✅ quét lịch sử git 17/12, sạch | ☐ |
| B20 | **Evidence**: `CLAIMS.md` theo mẫu (STT, khẳng định, bảng/hình, dữ liệu, chương trình, trạng thái) | ✅ | ☐ |
| B21 | **Evidence**: rà cỡ mẫu và đơn vị độc lập; tách dev/hiệu chỉnh/test; ground truth; timeout và ca bị loại; CI, effect size, Holm; số thống nhất giữa các bản | ✅ `Evidence/STATISTICS_REVIEW.md` | ☐ |
| B22 | **Presentation**: slide bảo vệ PDF + nguồn | ☐ | ☐ |
| B23 | **Presentation**: slide tiến độ cũ đã khôi phục vào repo | ✅ | ☐ |
| B24 | **Presentation**: phần demo công cụ và tái lập 1 kết quả chính | ☐ | ☐ |
| B25 | **Research**: Blueprint đủ 7 mục, có tên thành viên muốn tiếp tục | ◐ đủ 7 mục, chờ tên thành viên tiếp tục | ☐ |
| B26 | `README.md`: đề tài, thành viên, kết quả chính, link trực tiếp tới mọi sản phẩm | ✅ | ☐ |
| B27 | `REVIEW_RESPONSE.md`: tiếp thu mọi nhận xét (kể cả thông báo này; FINAL: góp ý 21/12) | ✅ phần thông báo IT5440 | ☐ |
| B28 | `CONTRIBUTIONS.md` khớp lịch sử commit và báo cáo | ◐ chờ nhóm điền bảng đóng góp | ☐ |
| B29 | `AI_USAGE.md` | ✅ | ☐ |

## C. Chốt phiên bản (nhóm trưởng)

| # | Mục | R3 | FINAL |
|---|---|---|---|
| C1 | Kiểm lần cuối tính đầy đủ và nhất quán toàn bộ hồ sơ | ☐ | ☐ |
| C2 | Chỉ một bản chính thức cho mỗi tài liệu; bản cũ ghi rõ là bản cũ hoặc đã bỏ | ☐ | ☐ |
| C3 | Merge nhánh `it5440-final` vào `main`, push | ☐ | ☐ |
| C4 | Tạo và push tag (`git tag -a IT5440-R3-20261220` / `IT5440-FINAL-20261223`); ghi commit SHA | ☐ | ☐ |
| C5 | Thầy có quyền truy cập repo; mở link tag từ trình duyệt không đăng nhập (nếu public) | ☐ | ☐ |
| C6 | Không sửa tag đã nộp; thay đổi sau đó đi vào phiên bản kế tiếp | ☐ | ☐ |
| C7 | Gửi thông báo hoàn thành cho thầy theo mẫu dưới đây | ☐ | ☐ |

Mẫu thông báo:

| Nội dung | Thông tin |
|---|---|
| Nhóm và đề tài | M4 · nhóm trưởng: … · QLScout · *QLScout: Verified, Explainable Synthesis of CodeQL Taint Queries from Security Fixes* |
| Phiên bản | https://github.com/Ng-Vanh/QLScout · tag … · commit … |
| Tài liệu | link bài báo PDF, LaTeX, báo cáo, slide |
| Công cụ | QLScout v… · link mã nguồn · INSTALL.md · REPRODUCE.md |
| Tiến độ | việc còn thiếu · link REVIEW_RESPONSE.md · link Research/BLUEPRINT.md · thành viên đăng ký tiếp tục |

## D. Chuẩn bị bảo vệ (26/12)

| # | Mục | Xong |
|---|---|---|
| D1 | Trình bày đóng góp quan trọng nhất và khác biệt với công trình gần nhất (VulFix2Rule, QLCoder) | ☐ |
| D2 | Giải thích một phương pháp/định lý trọng tâm (đề xuất: RGX + Relative completeness, hoặc Correctness w.r.t. the checker) | ☐ |
| D3 | Demo: chạy QLScout trên 1 CVE của gói repro + tính lại 1 bảng chính từ log; đã tập trên đúng máy sẽ dùng, có phương án offline | ☐ |
| D4 | Giải trình 1 kết quả bất lợi, 1 phản ví dụ, 1 hạn chế (ground truth Python, vi phạm A1/A7, timeout) | ☐ |
| D5 | Trình bày phương án phát triển bài báo (ISSTA 2027) | ☐ |
| D6 | Mỗi thành viên nắm bài toán, phương pháp, kết quả chính, giới hạn và giải trình được phần mình làm (tập hỏi đáp chéo) | ☐ |
