# Sử dụng LLM và chi phí API

**Nguồn:** hai tệp xuất usage từ trang quản lý của DeepSeek, mỗi tệp một tài khoản. Dữ liệu tính theo ngày (giờ Việt Nam),
từ 13/11/2026 đến 03/12/2026 (16 ngày có phát sinh).

Repo chỉ lưu số liệu tổng hợp; mã người dùng và tên API key trong tệp gốc không được đưa vào. Hai tài khoản không trùng
ngày, nên cộng trực tiếp được.

## Tổng hợp

| Mô hình | Lượt gọi | Token đầu vào (cache hit) | Token đầu vào (cache miss) | Token đầu ra | Chi phí (USD) |
|---|---:|---:|---:|---:|---:|
| `deepseek-v4-flash` | 71.251 | 1.405.751.575 | 179.980.095 | 84.376.691 | 100,15 |
| `deepseek-v4-pro` | 7.034 | 94.173.824 | 23.263.382 | 9.218.187 | 49,06 |
| **Tổng** | **78.285** | 1.499.925.399 | 203.243.477 | 93.594.878 | **149,21** |

**Đơn giá ghi trong tệp usage** (USD/triệu token). Mỗi loại có hai mức; mức thấp bằng một nửa mức cao.

| Mô hình | Cache hit | Cache miss | Đầu ra |
|---|---|---|---|
| `deepseek-v4-flash` | 0,003 / 0,006 | 0,15 / 0,30 | 0,60 / 1,20 |
| `deepseek-v4-pro` | 0,022 / 0,044 | 0,66 / 1,32 | 1,98 / 3,96 |

Chi phí tính lại bằng đơn giá × số lượng khớp với cột chi phí của nhà cung cấp, đến cent.

## Phạm vi và giới hạn

- **Số liệu gồm toàn bộ việc dùng API của dự án:** phát triển, chạy thử và mọi lượt chạy thực nghiệm có
  LLM (QLScout, các agent, QLScout+Agent, vai trò LLM, lặp lại, ngân sách). Tệp usage không tách được chi phí
  theo từng lượt chạy hay từng CVE.
- **`deepseek-v4-pro`** phát sinh từ 22/11 đến 03/12. Trong các thực nghiệm đã công bố, mô hình này chỉ dùng cho phép
  kiểm `l7_strong` (3 lần × 26 CVE).
- **Chi phí trên mỗi ca** trong bài báo được báo bằng token (trung vị 140k token cho một ca giải được, có LLM;
  `report_results.json`, khóa `rq3_cost`), không bằng tiền.
- **Đối chiếu với QLCoder:** QLCoder báo trung bình 2,90 USD mỗi CVE với Claude. Toàn bộ dự án này, gồm cả phát triển,
  tốn 149,21 USD với DeepSeek. Hai con số khác mô hình và khác bảng giá nên chỉ so được về bậc độ lớn.
