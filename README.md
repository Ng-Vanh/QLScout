# QLScout

*Verified, explainable synthesis of CodeQL taint queries from security fixes.*

Đề tài 3-KH "Phân tích chương trình hướng bảo mật", nhóm M4, học phần IT5440, Thạc sĩ Khoa học máy tính, Đại học Bách
khoa Hà Nội. Giảng viên: PGS.TS. Huỳnh Quyết Thắng.

**Bài toán.** Từ bản vá của một CVE, QLScout sinh một truy vấn CodeQL báo lỗi trên phiên bản có lỗi và im lặng trên
phiên bản đã sửa. Công cụ tìm kiếm trên một dàn đặc tả taint có thể mở rộng (thuật toán RGX). Một truy vấn chỉ được
chấp nhận sau các lượt chạy thật của bộ phân tích trên cả hai phiên bản. Nếu truy vấn có barrier, bỏ barrier phải làm luồng
quay lại trên phiên bản đã sửa, và barrier phải phân biệt được với check cũ mà bản vá thay thế; 16 trong 52 truy vấn được
chấp nhận trên D-QLC có barrier, với 36 truy vấn còn lại kiểm tra nhân quả này đúng hiển nhiên. Quá trình này không dùng
nhãn tham chiếu. QLScout+Agent chỉ chuyển các
ca tìm kiếm từ chối, kèm chứng chỉ từ chối, cho một agent LLM được kiểm bằng cùng các ràng buộc.

## Thành viên

| Họ tên | MSHV |
|---|---|
| Nguyễn Việt Anh (nhóm trưởng) | 20262438M |
| Lường Mạnh Tú | 20262086M |
| Trịnh Quốc Vương | 20261224M |
| Võ Nguyễn Hoàng | 20261091M |
| Nguyễn Đình Hiếu | 20261223M |
| Nguyễn Quang Huy | 20262084M |
| Trịnh Văn Hậu | 20261126M |

Phân công: [CONTRIBUTIONS.md](CONTRIBUTIONS.md).

## Kết quả chính

| Kết quả | Giá trị | Trạng thái |
|---|---|---|
| Ràng buộc H2, H3, S1 làm bộ kiểm cho agent LLM (49 CVE) | false accept giảm từ 12 xuống 3 (p_H = 0,035); precision từ 30/42 lên 34/37 (+20,5 điểm, CI theo cụm repo [6,9; 34,7]) | đã kiểm chứng (Java) |
| Độ chính xác của truy vấn QLScout chấp nhận, D-QLC (160 CVE Java) | 45/52 = 86,5 % [75, 93]; CodeQL-SE 5,7 % (trả lời 159/159), PatchSig 55,4 % (157/160), LLM-OneShot 43,8 % (32/129) | đã kiểm chứng |
| QLScout so với LLM-Agent trên cùng 49 CVE | false accept 1 so với 12 (p_H = 0,014); precision 15/16 so với 30/42 (Fisher p = 0,087); số ca đúng 15 so với 30 | phần false accept đã kiểm chứng; phần precision chưa có ý nghĩa thống kê |
| Truy vấn được chấp nhận có kiểm tra nhân quả thật (H4) | 16/52 trên D-QLC; đúng 16/16, so với 29/36 khi không có barrier (Fisher p = 0,085) | đã kiểm chứng phần đếm; chênh lệch chưa có ý nghĩa thống kê, tác dụng của H4, H5 chưa đo được |
| Nhãn H6 dự đoán bất biến khi đổi tên định danh | 93 % so với 27 % (p < 10⁻⁴) | đã kiểm chứng |
| QLScout+Agent so với kết quả công bố của QLCoder | 69,2 % so với 50,9 % (+18,2 điểm %, CI theo cụm repo [9,4; 26,8]); không hơn agent cùng mô hình có cùng bộ kiểm | đã kiểm chứng; so sánh trộn khác biệt mô hình và phiên bản CodeQL |
| QLScout một mình so với QLCoder | giải ít hơn (45 so với 82 CVE), chủ yếu do giới hạn thời gian | kết quả âm |
| Python (50 CVE) | độ chính xác 100 % | thăm dò: nhãn suy ra từ bản vá |
| Bảo đảm lý thuyết | tính đúng đối với bộ kiểm với mọi đầu ra của LLM; dừng; cải thiện đơn điệu; bất biến khi đổi tên và đầy đủ tương đối, có điều kiện | đã kiểm toán |

Bảng đầy đủ khẳng định – bằng chứng: [Evidence/CLAIMS.md](Evidence/CLAIMS.md).

Bài báo chưa được gửi đi đâu. Nơi nộp và lịch nộp chỉ chốt sau khi thống nhất với giảng viên.

## Sản phẩm

| Thành phần | Nội dung | Đường dẫn |
|---|---|---|
| **Reference** | các bài được so sánh trực tiếp (PDF của các bài có giấy phép cho chia sẻ, liên kết cho các bài còn lại), tìm và sàng lọc tài liệu theo PRISMA 2020, Matrix of Novelty | [reference/](reference/), [reference/NOVELTY_MATRIX.md](reference/NOVELTY_MATRIX.md), [PRISMA](code/qlscout/experiments/literature/README.md) |
| **Paper** | **bản chính thức: [QLScout-submission.pdf](paper/QLScout-submission.pdf)** (12 trang, ẩn danh). Kèm theo: bản arXiv cùng nội dung và có phụ lục chứng minh, nguồn LaTeX. Bản ISSTA 2027 đã lưu trữ, không cập nhật | [QLScout-arxiv.pdf](paper/QLScout-arxiv.pdf), [paper/latex/](paper/latex/), [paper/archive/](paper/archive/) |
| **Report** | tiểu luận (PDF và nguồn LaTeX) | [QLScout-M4.pdf](paper/QLScout-M4.pdf), [paper/essay/](paper/essay/) |
| **Code** | mã nguồn, benchmark, kết quả, test, Dockerfile, gói tái lập 5 CVE | [code/](code/), [INSTALL.md](INSTALL.md), [REPRODUCE.md](REPRODUCE.md), [ARTIFACT.md](ARTIFACT.md) |
| **Evidence** | kiểm toán định lý, phạm vi bảo đảm, nhãn tham chiếu, nguồn gốc số liệu, khẳng định – bằng chứng, chi phí LLM, script kiểm số liệu | [Evidence/](Evidence/): [THEOREM_AUDIT.md](Evidence/THEOREM_AUDIT.md), [GROUND_TRUTH.md](Evidence/GROUND_TRUTH.md), [PROVENANCE.md](Evidence/PROVENANCE.md), [CLAIMS.md](Evidence/CLAIMS.md), [STATISTICS_REVIEW.md](Evidence/STATISTICS_REVIEW.md), [LLM_USAGE.md](Evidence/LLM_USAGE.md), [check_numbers.py](Evidence/check_numbers.py) |
| **Presentation** | slide bảo vệ (PDF và PPTX, nguồn sinh slide), slide báo cáo tiến độ | [QLScout_defense_final.pdf](slides/QLScout_defense_final.pdf), [slides/source/](slides/source/), [slides/progress/](slides/progress/) |
| **Research** | đề xuất nghiên cứu tiếp theo | [Research/BLUEPRINT.md](Research/BLUEPRINT.md) |
| Giải trình nhận xét | tiếp thu nhận xét của giảng viên | [REVIEW_RESPONSE.md](REVIEW_RESPONSE.md) |
| Phân công | đóng góp của từng thành viên | [CONTRIBUTIONS.md](CONTRIBUTIONS.md) |
| Sử dụng AI | công cụ, phạm vi, cách kiểm tra | [AI_USAGE.md](AI_USAGE.md) |

## Bắt đầu nhanh

```bash
cd code
python -m qlscout.experiments fetch-baselines qlcoder
python -m qlscout.experiments.stats_report --out /tmp/stats.json
cmp /tmp/stats.json qlscout/experiments/results/stats.json   # tái lập mọi kiểm định của bài báo
cd .. && python Evidence/check_numbers.py                    # số liệu trong tài liệu khớp tệp kết quả
```

Giấy phép: MIT ([LICENSE](LICENSE)). Trích dẫn: [CITATION.cff](CITATION.cff).
