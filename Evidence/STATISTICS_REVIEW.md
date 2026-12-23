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
- **Hạn chế:** một số repo đóng góp nhiều CVE, nên các CVE không hoàn toàn độc lập (159 CVE ghép cặp đến từ 100 repo). Các chênh lệch
  chính có thêm khoảng tin cậy bootstrap lấy mẫu lại theo repo (§5).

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

- **Khoảng tin cậy:** Wilson 95 % cho mọi tỉ lệ.
- **Khoảng tin cậy theo cụm repo:** bootstrap phân vị 95 %, lấy mẫu lại cả repo, 20.000 lần, seed 2026 (`stats.json`, khóa
  `cluster_ci`):

  | Đại lượng | Ước lượng | CI 95 % | CVE / repo |
  |---|---:|---|---:|
  | Precision, LLM-Agent+Check − LLM-Agent | +20,5 điểm | [6,9; 34,7] | 49 / 41 |
  | Precision, QLScout − LLM-Agent | +22,3 điểm | [2,6; 40,5] | 49 / 41 |
  | Precision của QLScout trên D-QLC | 86,5 % | [77,6; 94,8] | 160 / 101 |
  | Success, QLScout+Agent − LLM-Agent+Check | 0,0 điểm | [−10,2; +9,6] | 49 / 41 |
  | Success, QLScout+Agent − QLCoder (công bố) | +18,2 điểm | [9,4; 26,8] | 159 / 100 |

  Dòng thứ hai dựa trên 1 lỗi trong 16 truy vấn, nên bootstrap không ổn định; kết luận dùng kiểm định Fisher (p = 0,087).
- **So sánh khi một phương pháp được từ chối** (`stats.json`, khóa `selective`): một công cụ từ chối mọi ca sẽ không có false
  accept, nên McNemar trên false accept không trả lời câu hỏi về precision. Precision được so trên các truy vấn mỗi bên chấp
  nhận (15/16 so với 30/42, Fisher p = 0,087) và trên 15 CVE cả hai cùng chấp nhận (14 so với 15), theo hướng selective
  classification (El-Yaniv và Wiener, JMLR 2010). RH1a của bài báo và RH2a của tiểu luận vì vậy được tách thành hai phần.
- **Không đặt biên non-inferiority trước** cho so sánh 34 = 34 với LLM-Agent+Check, nên kết quả này không chứng minh tương đương.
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

`python Evidence/check_numbers.py` so bảng tab:rq1 của bài báo, tiểu luận và slide, bốn bảng khác của bài báo và
các khẳng định chính với các tệp JSON. Kết quả ngày 23/12/2026: 119/119 khớp ([PROVENANCE.md](PROVENANCE.md) §5).
