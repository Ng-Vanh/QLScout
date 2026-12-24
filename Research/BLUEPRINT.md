# Đề xuất nghiên cứu tiếp theo (Research Blueprint)

Phương án phát triển QLScout sau học phần, theo 7 mục của thông báo IT5440 (mục 2.7).

## 1. Kết quả có thể kế thừa

- **Ràng buộc chấp nhận không cần nhãn tham chiếu** (H2–H5, S1, nhãn H6). Phần H2, H3, S1 đã cho thấy dùng được độc lập
  với tìm kiếm: làm bộ kiểm cho một agent LLM, chúng giảm false accept từ 12 xuống 3 (p_H = 0,035, Java).
- **Thuật toán RGX** (evidence tensor, khai thác chính xác, mở rộng theo residual) cùng các kết quả lý thuyết đã kiểm
  toán: tính đúng đối với bộ kiểm với mọi đầu ra của LLM, dừng, cải thiện đơn điệu, bất biến khi đổi tên, đầy đủ tương
  đối có điều kiện ([Evidence/THEOREM_AUDIT.md](../Evidence/THEOREM_AUDIT.md)).
- **Hệ thống mã nguồn mở:** lõi độc lập ngôn ngữ cùng adapter Java và Python; bộ dữ liệu D-test-P gồm 50 CVE Python; log
  6.811 đơn vị chạy; script thống kê tái lập từng byte.
- **Hồ sơ kiểm chứng:** script so số liệu, đo nhãn tham chiếu, nguồn gốc số liệu.

## 2. Hạn chế khoa học cần giải quyết

| Hạn chế | Bằng chứng hiện có |
|---|---|
| Nhãn tham chiếu phụ thuộc bản vá: Java 77,7 % nhãn không phải test nằm trong ΔV; Python gần như trùng ΔV | [GROUND_TRUTH.md](../Evidence/GROUND_TRUTH.md) |
| Chỉ 16/52 truy vấn được chấp nhận trên D-QLC có barrier; H4 và H5 chưa được chứng tỏ bằng thống kê (ablation 12 so với 13, 14 so với 13) | THEOREM_AUDIT §2.4 |
| Đầy đủ tương đối cần A1 chính xác, nhưng với CodeQL A1 chỉ xấp xỉ và độ lệch chưa được đo | THEOREM_AUDIT §2.2 |
| A7, A8 bị vi phạm: 3 CVE chỉ giải được nhờ LLM, 5 CVE mất vì hết giờ | `stats.json` (`rq5_llm`) |
| Độ phủ của tìm kiếm thấp, chủ yếu do giới hạn thời gian của bộ phân tích (68 lần từ chối vì chi phí) | `report_results.json` (`refusals`) |
| Hai lựa chọn cài đặt (quy tắc bỏ nâng T, luật PF-2) chỉ là heuristic, có thể làm mất nghiệm (A9) | THEOREM_AUDIT §1.2 |
| Chưa ghi và phát lại được các lượt gọi LLM | REPRODUCE.md |

## 3. Bài toán và câu hỏi nghiên cứu tiếp theo

- **RQ-A (đánh giá độc lập):** trên nhãn không lấy từ bản vá (PoC, báo cáo khai thác, gán nhãn độc lập có kappa), độ
  chính xác của truy vấn được QLScout chấp nhận còn cao hơn agent LLM không có bộ kiểm không?
- **RQ-B (vai trò nhân quả):** H4 và H5 có giảm false accept trên tập CVE mà bản vá thêm hoặc sửa một check (cơ chế G)
  không, khi cỡ mẫu đủ lớn?
- **RQ-C (lý thuyết với bộ giải xấp xỉ):** phát biểu và chứng minh được bảo đảm đầy đủ khi A1 chỉ đúng với xác suất hoặc
  với sai số giới hạn không?
- **RQ-D (độ phủ):** đánh giá gia tăng (incremental evaluation) hoặc thu nhỏ database có giảm số ca hết giờ mà vẫn giữ
  được các bảo đảm không?

## 4. Phương pháp và thuật toán dự kiến

- **Đo và mô hình hóa độ lệch của A1:** ghi `E1_jaccard_old` cho mọi lượt kiểm, rồi phát biểu lại các định lý với sai số
  ε_A1 (đơn điệu xấp xỉ, có cận trên xác suất lỗi).
- **Sửa hai lựa chọn heuristic để loại giả thiết A9:**
  - quy tắc bỏ nâng T chỉ áp dụng khi mọi cặp đều vi phạm H3 hoặc S1;
  - luật PF-2 phải mở một residual riêng khi bỏ qua một cặp.
- **Đánh dấu bước chuyển χ đã rollback là đã chết,** để định lý dừng không cần điều kiện.
- **Đánh giá gia tăng giữa P⁻ và P⁺:** chỉ chạy lại phần database bị ảnh hưởng bởi ΔV, để giảm vi phạm A8.
- **Thử lại từng atom sau khi rollback một lô,** để atom của nghiệm không mất vì atom khác chậm; A8 khi đó yếu hơn.
- **Chế độ ghi và phát lại cho LLM,** để tái lập offline các lượt chạy có LLM.
- **DOI trên Zenodo cho dữ liệu,** trước khi nộp bài.

## 5. Thực nghiệm cần bổ sung

| Thực nghiệm | Mục đích |
|---|---|
| Gán nhãn độc lập cho D-test-P và một mẫu Java (2 người không xem ΔV và đầu ra công cụ, Cohen's kappa) | trả lời RQ-A |
| So ΔV theo cả tệp lẫn tên callable (lớp ẩn danh trùng tên, CVE-2021-30181), chạy lại các CVE bị ảnh hưởng | sửa lỗi quan hệ chạm của H2, H3 |
| Tách kết quả theo vị trí nhãn trên tập lớn hơn (đã làm trên D-QLC, chưa có truy vấn nào có nhãn xác nhận là ngoài ΔV) | đo phần độ chính xác do trùng lặp với ΔV |
| **Ưu tiên 1.** Ablation H4, H5 trên các CVE mà bản vá thêm hoặc siết một check, cỡ mẫu tính trước | trả lời RQ-B; đây cũng là điểm phân biệt với VulFix2Rule, vốn đã có phép thử hai phiên bản và giới hạn số cảnh báo |
| Đo độ lệch tensor so với lượt chạy thật cho mọi nghiệm được kiểm | định lượng A1 |
| Chạy lại QLCoder cùng mô hình và cùng phiên bản CodeQL | tách ảnh hưởng của mô hình và phiên bản khỏi ảnh hưởng của phương pháp |
| Mở rộng sang C/C++ hoặc JavaScript | kiểm tính độc lập ngôn ngữ |

## 6. Nơi dự kiến công bố

- **Bản chính thức hiện tại:** `paper/QLScout-submission.pdf` (12 trang). Bài **chưa gửi đi đâu**.
- **Nơi nộp và lịch nộp:** chưa chốt; nhóm và giảng viên thống nhất trước, rồi README và mục 7 cập nhật theo. ISSTA 2027 (hạn
  11/01/2027) là một phương án đã khảo sát; bản theo định dạng PACMSE được lưu ở `paper/archive/issta2027/` và không cập nhật.
- **Bản đầy đủ:** arXiv (cs.CR, cross-list cs.SE, cs.PL), kèm phụ lục chứng minh.
- **Điều kiện:** chỉ đăng arXiv và nộp hội nghị sau khi thống nhất với giảng viên về nội dung khoa học, danh sách
  tác giả và phương án công bố (thông báo IT5440, mục 2.2).
- **Nếu bài nhận Major Revision:** dùng kết quả của Phương án 2 (P2.1 chạy lại QLCoder cùng mô hình, P2.2 nhãn Python độc
  lập, P2.3 chạy lại các ca hết giờ) cho bản sửa.
- **Phương án sau đó:** bản mở rộng có thêm RQ-B và RQ-C gửi một tạp chí kỹ nghệ phần mềm hoặc an toàn thông tin. Nhóm
  sẽ chọn tạp chí cụ thể cùng giảng viên.

## 7. Kế hoạch và thành viên tiếp tục

| Thời gian | Công việc |
|---|---|
| sau bảo vệ (26/12/2026) | thống nhất với giảng viên về nội dung, tác giả, nơi nộp và lịch; chỉ sau đó mới nộp hội nghị hoặc đăng arXiv |
| 01–04/2027 | Phương án 2: P2.1, P2.2 (cũng là RQ-A), P2.3 |
| 01–04/2027 | sửa các heuristic A9 và rollback; chế độ ghi và phát lại LLM; đo A1 |
| 04–05/2027 | viết bản sửa theo nhận xét của nơi nộp (nếu có) |
| sau 06/2027 | ablation H4, H5 mở rộng (RQ-B); lý thuyết với bộ giải xấp xỉ (RQ-C); bản tạp chí |

**Thành viên muốn tiếp tục nghiên cứu cùng giảng viên:** Nguyễn Việt Anh (nhóm trưởng, điều phối), Nguyễn Quang Huy
(phương pháp, lý thuyết, công cụ), Trịnh Quốc Vương, Nguyễn Đình Hiếu, Lường Mạnh Tú.
