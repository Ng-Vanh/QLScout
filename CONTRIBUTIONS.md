# Phân công và đóng góp của các thành viên

Nhóm M4, học phần IT5440, giảng viên PGS.TS. Huỳnh Quyết Thắng.

## 1. Đóng góp theo giai đoạn

Dự án được chia thành 16 giai đoạn theo đúng trình tự nghiên cứu (đặt bài toán → tài liệu → khoảng trống → ý tưởng →  
khung lý thuyết → công cụ → thực nghiệm → đánh giá → thực nghiệm lại → kiểm toán → phản biện nội bộ → viết → bảo vệ),  
cộng thêm việc quản lý dự án (#17) diễn ra xuyên suốt.  
Tiểu luận §6.4 dùng cùng cách đếm: 16 giai đoạn và quản lý dự án (dòng 17).  
Mỗi thành viên phải giải trình được các giai đoạn mình **thực hiện**  
**chính** khi bảo vệ. Ở giai đoạn 13, hai người đọc chéo chứng minh là Nguyễn Quang Huy và Nguyễn Việt Anh;  
Nguyễn Quang Huy cũng tham gia viết chứng minh (giai đoạn 6), còn Nguyễn Việt Anh thì không.


| #   | Giai đoạn                                    | Nội dung                                                                                                                                                                                                                                                                              | Thực hiện chính                    | Hỗ trợ                                                 | Sản phẩm, bằng chứng                                                                                                                                      |
| --- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------- | ------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Đặt bài toán                                 | chọn hướng kiểm định chương trình hướng bảo mật; phát biểu bài toán sinh truy vấn CodeQL từ bản vá CVE với tiêu chí hai phiên bản; chọn QLCoder làm điểm xuất phát                                                                                                                    | Nguyễn Việt Anh, Nguyễn Quang Huy  | Nguyễn Đình Hiếu                                       | slide tuần 1; tiểu luận Chương 1                                                                                                                          |
| 2   | Nghiên cứu các bài được giao                 | phân tích và phản biện chéo 4 bài (QLCoder, IRIS, …)                                                                                                                                                                                                                                  | Lường Mạnh Tú, Nguyễn Đình Hiếu    | Võ Nguyễn Hoàng (phản biện), Trịnh Văn Hậu (phản biện) | `slides/progress/` (tuần 1–2)                                                                                                                             |
| 3   | Tổng quan tài liệu có hệ thống               | từ khóa 4 nhóm, chuỗi truy vấn, sàng lọc PRISMA 2020 (7.208 → 48 bài), snowballing, bảng so sánh                                                                                                                                                                                      | Lường Mạnh Tú                      | Võ Nguyễn Hoàng (kiểm tra quyết định sàng lọc)         | `code/qlscout/experiments/literature/`; tiểu luận §2.2; `reference/README.md`                                                                             |
| 4   | Xác định khoảng trống và câu hỏi nghiên cứu  | khoảng trống G1–G6, RQ và giả thuyết RH1a–RH6, Matrix of Novelty                                                                                                                                                                                                                      | Trịnh Quốc Vương                   | Lường Mạnh Tú (phản biện), Trịnh Văn Hậu (phản biện)   | `reference/NOVELTY_MATRIX.md`; tiểu luận §1.2, §2.3                                                                                                       |
| 5   | Ý tưởng giải pháp                            | dàn đặc tả taint, ràng buộc chấp nhận H2–H6 và S1, evidence tensor, thuật toán RGX, vai trò của LLM, QLScout+Agent                                                                                                                                                                    | Nguyễn Quang Huy                   | Nguyễn Đình Hiếu, Nguyễn Việt Anh                      | tiểu luận §3.1–3.6; slide tuần 3                                                                                                                          |
| 6   | Khung lý thuyết                              | định nghĩa, mệnh đề và định lý (tính đúng đối với bộ kiểm, dừng, bất biến đổi tên, đầy đủ tương đối), chứng minh, độ phức tạp                                                                                                                                                         | Nguyễn Quang Huy, Nguyễn Đình Hiếu | Trịnh Quốc Vương                                       | tiểu luận Chương 3; phụ lục chứng minh của bài báo                                                                                                        |
| 7   | Xây dựng công cụ                             | cài đặt QLScout: chuẩn bị, facts, không gian giả thuyết, tìm kiếm, kiểm chứng, sinh truy vấn QL, agent; unit test                                                                                                                                                                     | Nguyễn Quang Huy                   | Nguyễn Đình Hiếu                                       | `code/qlscout/`, `code/tests/`                                                                                                                            |
| 8   | Thiết kế thực nghiệm                         | bộ dữ liệu D-test-J, D-QLC, D-test-J60, D-test-P và nhãn Python; tách tập phát triển và kiểm tra; baseline (CodeQL-SE, PatchSig, LLM-OneShot, LLM-Agent, +Check); cấu hình, seed, chỉ số                                                                                              | Nguyễn Đình Hiếu                   | Nguyễn Quang Huy, Trịnh Quốc Vương                     | `experiments/datasets.py`, `baselines.py`, `configs.py`, `data/gt_python.csv`                                                                             |
| 9   | Chạy thực nghiệm                             | chạy các lượt chính, baseline và ablation trên Kaggle; thu và lưu kết quả theo từng CVE                                                                                                                                                                                               | Võ Nguyễn Hoàng, Trịnh Văn Hậu     | Nguyễn Quang Huy (hạ tầng Kaggle)                      | `experiments/results/kaggle_units.json`; `Evidence/PROVENANCE.md`                                                                                         |
| 10  | Kiểm tra kết quả và đánh giá                 | chấm Success bằng bộ chấm của QLCoder; khoảng tin cậy Wilson, McNemar, Fisher, hiệu chỉnh Holm; phân tích kết quả âm và giả thuyết bị bác bỏ                                                                                                                                          | Trịnh Quốc Vương                   | Võ Nguyễn Hoàng (kiểm tra số liệu)                     | `experiments/stats_report.py`, `results/stats.json`; `Evidence/STATISTICS_REVIEW.md`; tiểu luận Chương 4                                                  |
| 11  | Thực nghiệm lại và tái lập                   | sửa lỗi sau đánh giá và chạy lại; tái lập từng byte file thống kê; gói tái lập 5 CVE; INSTALL, REPRODUCE, Dockerfile; cài thử trên máy khác                                                                                                                                           | Nguyễn Quang Huy                   | Trịnh Văn Hậu (cài thử trên máy khác), Võ Nguyễn Hoàng | `code/repro/`, `INSTALL.md`, `REPRODUCE.md`, `ARTIFACT.md`; bản phát hành `v1.0.0`                                                                        |
| 12  | Kiểm toán định lý và hồ sơ bằng chứng        | đối chiếu 20 kết quả lý thuyết với mã; phạm vi bảo đảm; độc lập của nhãn tham chiếu; nguồn gốc số liệu; bảng khẳng định – bằng chứng; script kiểm số liệu                                                                                                                             | Nguyễn Việt Anh, Trịnh Quốc Vương  | Nguyễn Quang Huy                                       | `Evidence/` (THEOREM_AUDIT, GROUND_TRUTH, PROVENANCE, CLAIMS, `check_numbers.py`)                                                                         |
| 13  | Phản biện nội bộ                             | đọc chéo và xác nhận các chứng minh đã sửa (#6, #10, #12, #15, #16) (Nguyễn Quang Huy, Nguyễn Việt Anh); phản biện số liệu và cách diễn đạt trước mỗi lần nộp                                                                                                                    | Nguyễn Quang Huy, Nguyễn Việt Anh (đọc chéo); Võ Nguyễn Hoàng, Trịnh Văn Hậu (phản biện số liệu, cách diễn đạt) | Lường Mạnh Tú (phản biện số liệu)                      | `Evidence/THEOREM_AUDIT.md` §1.3                                                                                                                          |
| 14  | Viết bài báo                                 | bản chính thức 12 trang, bản arXiv có phụ lục; Threats to Validity                                                                                                                                                                                                           | Nguyễn Quang Huy, Nguyễn Việt Anh  | Trịnh Quốc Vương, Nguyễn Đình Hiếu                     | `paper/latex/`, `paper/*.pdf`                                                                                                                             |
| 15  | Viết tiểu luận                               | tiểu luận đầy đủ: quá trình hình thành ý tưởng, chứng minh, xây dựng công cụ, kết quả âm, sử dụng AI                                                                                                                                                                                  | Lường Mạnh Tú, Nguyễn Đình Hiếu    | Trịnh Văn Hậu (kiểm tra), Võ Nguyễn Hoàng (kiểm tra)   | `paper/essay/`, `paper/QLScout-M4.pdf`                                                                                                                    |
| 16  | Slide, demo, giải trình và đề xuất tiếp theo | slide bảo vệ và slide tiến độ; kịch bản demo tái lập một kết quả; bảng giải trình nhận xét; Research Blueprint                                                                                                                                                                        | Nguyễn Việt Anh, Lường Mạnh Tú     | Nguyễn Quang Huy (demo), Trịnh Văn Hậu                 | `slides/`, `REVIEW_RESPONSE.md`, `Research/BLUEPRINT.md`                                                                                                  |
| 17  | Quản lý dự án (xuyên suốt)                   | lập kế hoạch và mốc tiến độ; chia việc và theo dõi; tổ chức họp nhóm và báo cáo tuần; làm đầu mối liên lạc với giảng viên; quản lý repo GitHub (nhánh, pull request, bản phát hành, Git tag); kiểm tra tính đầy đủ và nhất quán của hồ sơ trước mỗi lần nộp; gửi thông báo hoàn thành | Nguyễn Việt Anh                    | Nguyễn Quang Huy                                       | slide báo cáo tiến độ `slides/progress/`; `REVIEW_RESPONSE.md`; lịch sử commit, pull request, tag `v1.0.0`, `IT5440-R3-20261220`, tag bản cuối |




### 1.1. Tóm tắt theo thành viên


| Thành viên                    | Thực hiện chính (số giai đoạn) | Hỗ trợ           | Tiếp tục nghiên cứu |
| ----------------------------- | ------------------------------ | ---------------- | ------------------- |
| Nguyễn Việt Anh (nhóm trưởng) | 1, 12, 13, 14, 16, 17          | 5                | có                  |
| Lường Mạnh Tú                 | 2, 3, 15, 16                   | 4, 13            | có                  |
| Trịnh Quốc Vương              | 4, 10, 12                      | 6, 8, 14         | có                  |
| Võ Nguyễn Hoàng               | 9, 13                          | 2, 3, 10, 11, 15 | không               |
| Nguyễn Đình Hiếu              | 2, 6, 8, 15                    | 1, 5, 7, 14      | có                  |
| Nguyễn Quang Huy              | 1, 5, 6, 7, 11, 13, 14         | 8, 9, 12, 16, 17 | có                  |
| Trịnh Văn Hậu                 | 9, 13                          | 2, 4, 11, 15, 16 | không               |




### 1.2. Thay đổi phân công so với tuần 1

Phân công tuần 1 lấy từ slide 2 của [báo cáo tuần 1](slides/progress/BaoCao_TienDo_Tuan1_Nhom3.pptx).

**Lý do chung:** ở tuần 1 nhóm còn đang tìm hướng đi theo QLCoder, nên việc được chia theo các bài báo cần đọc. Khi chốt hướng
QLScout, nhóm chia lại việc theo các giai đoạn ở bảng §1.

| Thành viên | Nhiệm vụ tuần 1 | Khác ở bảng §1 | Lý do |
|---|---|---|---|
| Nguyễn Việt Anh | phân tích Paper 1; chốt bài toán, khoảng trống, RQ; điều phối; slide | thêm kiểm toán định lý và Evidence (12), viết bài báo (14) | chia lại việc khi chốt hướng QLScout |
| Lường Mạnh Tú | phản biện Paper 1 và 4; từ khóa; tìm và phân loại tài liệu | thêm viết tiểu luận (15), slide (16) | chia lại việc khi chốt hướng QLScout |
| Trịnh Quốc Vương | phân tích Paper 2; phản biện RQ; bảng so sánh 4 bài | chuyển sang chủ trì khoảng trống và RQ (4); thêm đánh giá thống kê (10), kiểm toán (12) | chia lại việc khi chốt hướng QLScout |
| Võ Nguyễn Hoàng | phản biện Paper 2; chủ trì khoảng trống; bản thảo RQ | chuyển việc chủ trì khoảng trống cho Trịnh Quốc Vương; sang chạy thực nghiệm (9), phản biện nội bộ (13) | chia lại việc khi chốt hướng QLScout |
| Nguyễn Đình Hiếu | phân tích Paper 3; chủ trì phương pháp và baseline; dataset, chỉ số | hỗ trợ ý tưởng (5) thay vì chủ trì; thêm lý thuyết (6), viết tiểu luận (15) | chia lại việc khi chốt hướng QLScout |
| Nguyễn Quang Huy | phản biện Paper 3; cùng thiết kế phương pháp; PoC, môi trường | chủ trì ý tưởng (5); thêm lý thuyết (6), tái lập (11), bài báo (14) | chia lại việc khi chốt hướng QLScout |
| Trịnh Văn Hậu | phân tích Paper 4; tài liệu tham khảo; outline bài báo; slide | sang chạy thực nghiệm (9), phản biện nội bộ (13); hỗ trợ slide (16) | chia lại việc khi chốt hướng QLScout |

### 1.3. Giai đoạn 9: ai chạy tập nào

Các lượt chạy do nhóm phụ trách giai đoạn 9 thực hiện chung; nhóm **không ghi riêng** ai chạy tập nào. Kết quả được thu đến hết
ngày 03/12/2026.

| Tập hoặc nhóm lượt chạy | Người phụ trách |
|---|---|
| D-QLC và D-test-J, cấu hình chính (`main_llm`, `main_nollm`) | Võ Nguyễn Hoàng, Trịnh Văn Hậu; hạ tầng: Nguyễn Quang Huy |
| Baseline (CodeQL-SE, PatchSig, LLM-OneShot, LLM-Agent, +Check) và QLScout+Agent | Võ Nguyễn Hoàng, Trịnh Văn Hậu; hạ tầng: Nguyễn Quang Huy |
| Ablation, ngân sách, vai trò LLM, lặp lại (D-test-J60) | Võ Nguyễn Hoàng, Trịnh Văn Hậu; hạ tầng: Nguyễn Quang Huy |
| D-test-P (Python) | Võ Nguyễn Hoàng, Trịnh Văn Hậu; hạ tầng: Nguyễn Quang Huy |
| Phép kiểm khái quát X2a, X2b, X2c | Võ Nguyễn Hoàng, Trịnh Văn Hậu; hạ tầng: Nguyễn Quang Huy |

### 1.4. Xác nhận của các thành viên

Đại diện nhóm xác nhận phân công ở tệp này cho cả nhóm ngày 24/12/2026. Đây không phải chữ ký riêng của từng người; thành viên
nào tự đọc và xác nhận thì ghi ngày vào bảng.

| Thành viên | Ngày xác nhận |
|---|---|
| Nguyễn Việt Anh | |
| Lường Mạnh Tú | |
| Trịnh Quốc Vương | |
| Võ Nguyễn Hoàng | |
| Nguyễn Đình Hiếu | |
| Nguyễn Quang Huy | |
| Trịnh Văn Hậu | |

## 2. Về lịch sử commit

Nhóm làm việc hằng ngày trên một repo riêng giữa các thành viên. Repo này chỉ dùng để cập nhật các kết quả và sản phẩm
nộp cho giảng viên, tránh các thay đổi trung gian không cần thiết. Vì vậy số commit và tên tác giả commit ở đây không
phản ánh mức đóng góp; bảng §1 là nguồn chính về phân công.
