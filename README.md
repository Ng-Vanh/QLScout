# QLScout

*Verified, explainable synthesis of CodeQL taint queries from security fixes.*

Đề tài 3-KH "Phân tích chương trình hướng bảo mật", nhóm M4, học phần IT5440, Thạc sĩ Khoa học máy tính, Đại học Bách
khoa Hà Nội. Giảng viên: PGS.TS. Huỳnh Quyết Thắng.

**Bài toán.** Từ bản vá của một CVE, QLScout sinh một truy vấn CodeQL báo lỗi trên phiên bản có lỗi và im lặng trên
phiên bản đã sửa. Công cụ tìm kiếm trên một dàn đặc tả taint có thể mở rộng (thuật toán RGX). Một truy vấn chỉ được
chấp nhận khi các lượt chạy thật của bộ phân tích cho thấy barrier của nó gây ra sự im lặng trên phiên bản đã sửa và
phân biệt được với check cũ mà bản vá thay thế; quá trình này không dùng nhãn tham chiếu. QLScout+Agent chỉ chuyển các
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
| Độ chính xác của truy vấn QLScout chấp nhận, D-QLC (160 CVE Java) | 86,5 % [75, 93]; các phương pháp luôn trả lời đạt 6–55 % | đã kiểm chứng |
| Cùng chỉ số trên 49 CVE có agent: QLScout so với LLM-Agent | 93,8 % [72, 99] so với 71,4 % | đã kiểm chứng |
| Ràng buộc H2, H3, S1 làm bộ kiểm cho agent LLM | false accept giảm từ 12 xuống 3 (p_H = 0,035) | đã kiểm chứng (Java) |
| Nhãn H6 dự đoán bất biến khi đổi tên định danh | 93 % so với 27 % (p < 10⁻⁴) | đã kiểm chứng |
| QLScout+Agent so với kết quả công bố của QLCoder | 69,2 % so với 50,9 % (+18,2 điểm %); không hơn agent cùng mô hình có cùng bộ kiểm | đã kiểm chứng; so sánh trộn khác biệt mô hình và phiên bản CodeQL |
| QLScout một mình so với QLCoder | giải ít hơn (45 so với 82 CVE), chủ yếu do giới hạn thời gian | kết quả âm |
| Python (50 CVE) | độ chính xác 100 % | thăm dò: nhãn suy ra từ bản vá |
| Bảo đảm lý thuyết | tính đúng đối với bộ kiểm với mọi đầu ra của LLM; dừng; cải thiện đơn điệu; bất biến khi đổi tên và đầy đủ tương đối, có điều kiện | đã kiểm toán |

Bảng đầy đủ khẳng định – bằng chứng: [Evidence/CLAIMS.md](Evidence/CLAIMS.md).

## Sản phẩm

| Thành phần | Nội dung | Đường dẫn |
|---|---|---|
| **Reference** | các bài được so sánh trực tiếp (PDF), tìm và sàng lọc tài liệu theo PRISMA 2020, Matrix of Novelty | [reference/](reference/), [reference/NOVELTY_MATRIX.md](reference/NOVELTY_MATRIX.md), [PRISMA](code/qlscout/experiments/literature/README.md) |
| **Paper** | bản nộp (12 trang, ẩn danh), bản arXiv có phụ lục chứng minh, bản ISSTA 2027, nguồn LaTeX | [QLScout-submission.pdf](paper/QLScout-submission.pdf), [QLScout-arxiv.pdf](paper/QLScout-arxiv.pdf), [QLScout-ISSTA2027.pdf](paper/QLScout-ISSTA2027.pdf), [paper/latex/](paper/latex/) |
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
