# Rà soát thống kê

Rà soát theo 6 điểm của thông báo IT5440 (mục 2.5). Nguồn: tiểu luận §4.2, `code/qlscout/experiments/stats_report.py`,
`stats.json`.

## 1. Cỡ mẫu và đơn vị quan sát độc lập

| Bộ dữ liệu | Số ca | Có database | Dùng trong kiểm định |
|---|---:|---:|---|
| D-test-J | 201 | 192 | mô tả |
| D-QLC (có kết quả công bố của QLCoder) | 161 | 160 | 160 (QLScout), 159 (QLScout+Agent, CodeQL-SE) |
| D-test-J60 (60 ca phân tầng theo CWE, seed cố định) | 60 | 57 | 49 ca mà mọi phương pháp đều có kết quả cuối |
| D-test-P (Python) | 50 | 50 | 50 |

- **Đơn vị quan sát là một CVE.** Các so sánh giữa phương pháp đều ghép cặp trên cùng tập CVE.
- **Kết quả chính dùng một lượt chạy cho mỗi (phương pháp, CVE),** cụ thể là kết quả cuối cùng (`kaggle_units.json`).
- **Độ ổn định được đo riêng:** 3 lần chạy trên 30 CVE (DeepSeek-V4-Flash) và trên 26 CVE (DeepSeek-V4-Pro).
- **9 ca Java không có database:** 7 ca thiếu commit có lỗi trong benchmark, 2 ca không build được.
- **Hạn chế:** một số repo đóng góp nhiều CVE, nên các CVE không hoàn toàn độc lập. Bài chưa có phân tích theo cụm repo.

## 2. Tách dữ liệu phát triển, hiệu chỉnh và kiểm tra

- **Thiết kế và tham số** được chốt trên D-dev-J (14 ca) và D-dev-P (6 ca) trước mọi lượt chạy kiểm tra. Hai tập này
  được loại khỏi D-test-J.
- **D-test-P** được chọn với seed cố định trước mọi lượt chạy.
- **Nhãn tham chiếu** chỉ được đọc ở bước chấm điểm, không bao giờ trong lúc tìm kiếm hay chạy agent.
- **Không có tập hiệu chỉnh riêng:** prior của họ bộ sinh học trên các ca phát triển.

## 3. Nhãn tham chiếu

Xem [GROUND_TRUTH.md](GROUND_TRUTH.md):
- **Java:** nhãn phụ thuộc mạnh vào bản vá (77,7 % nhãn không phải test nằm trong vùng thay đổi).
- **Python:** nhãn sinh từ bản vá, nên kết quả Python chỉ là thăm dò.

## 4. Dữ liệu thiếu, timeout, lỗi hạ tầng và ca bị loại

| Tình huống | Cách xử lý |
|---|---|
| Lỗi hạ tầng (mất phiên, hết bộ nhớ, database bị khóa) | chạy lại |
| Kết quả của chính phương pháp (accepted, refused, flagged, invalid) | là kết quả cuối, không chạy lại |
| Hết giới hạn thời gian | tính là thất bại (refused) |
| Truy vấn không biên dịch được (invalid) | tính là không giải được |
| Ca không có database | loại khỏi mọi phương pháp như nhau |
| Ca không có kết quả cuối ở một phương pháp | loại khỏi các so sánh ghép cặp liên quan (vì vậy D-test-J60 còn 49 ca) |

## 5. Khoảng tin cậy, độ lớn hiệu ứng, độ phân giải và hiệu chỉnh đa so sánh

- **Khoảng tin cậy:** Wilson 95 % cho mọi tỉ lệ. Không dùng bootstrap, nên không có tham số "số lần lấy mẫu lại".
- **So sánh ghép cặp (Java):** McNemar chính xác, hiệu chỉnh Holm trong từng họ kiểm định (`p_H`).
- **So sánh không ghép cặp (Python, H6):** Fisher chính xác.
- **Độ lớn hiệu ứng:**
  - với McNemar, báo cáo số cặp lệch (ví dụ 10 so với 1 cho bộ kiểm của agent);
  - với Fisher, báo cáo odds ratio (H6: 26,7);
  - với tỉ lệ, báo cáo hiệu số điểm % kèm khoảng tin cậy của từng tỉ lệ.
- **Độ phân giải của kiểm định:** với McNemar chính xác hai phía, p nhỏ nhất đạt được khi có d cặp lệch là 2 × 0,5^d.

  | Số cặp lệch d | p nhỏ nhất |
  |---:|---:|
  | 1 | 1,0 |
  | 2 | 0,5 |
  | 3 | 0,25 |
  | 4 | 0,125 |
  | 5 | 0,0625 |
  | 6 | 0,031 |

  Ablation các ràng buộc và quy tắc pruning trên 49 ca có không quá 4 cặp lệch: bỏ H4 là 1 so với 2, bỏ H5 là 2 so với
  1, bỏ S1 là 3 so với 1, bỏ verify là 2 so với 1, bỏ pruning là 0 so với 0. (Ablation batch thì khác: 0 so với 8, p
  thô 0,008, mất ý nghĩa sau Holm.) Với số cặp lệch như vậy, p nhỏ nhất đạt được là 0,125 hoặc lớn
  hơn, nên các kiểm định này **không thể** đạt ý nghĩa thống kê dù có hiệu ứng thật. Kết luận "không khác biệt" vì vậy
  nghĩa là "không đo được", không phải "không có tác dụng". THEOREM_AUDIT §2.4 và Research/BLUEPRINT RQ-B nêu điều này.

## 6. Số liệu thống nhất giữa các bản

`python Evidence/check_numbers.py` so bảng tab:rq1 của bài báo, bản ISSTA, tiểu luận và slide, cùng 15 khẳng định
chính, với các tệp JSON. Kết quả ngày 17/12/2026: 116/116 khớp ([PROVENANCE.md](PROVENANCE.md) §5).
