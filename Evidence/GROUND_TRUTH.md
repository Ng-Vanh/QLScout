# Nhãn tham chiếu và mức độc lập với bản vá

**Tiêu chí Success:** truy vấn báo một đường đi kết thúc trong một phương thức có lỗi theo nhãn trên P⁻ và không báo
trên P⁺.

Ràng buộc chấp nhận H2 và H3 đòi đường đi chạm vùng thay đổi ΔV, gồm các callable bị bản vá sửa (không tính test).
Nhãn càng trùng ΔV thì độ chính xác của truy vấn được chấp nhận càng là kết quả của cách xây dựng, chứ không phải bằng
chứng độc lập về phương pháp.

## 1. Nguồn nhãn

| | Java (D-test-J, D-QLC) | Python (D-test-P) |
|---|---|---|
| Tệp | `data/fix_info.csv` của CWE-Bench-Java, phân phối kèm QLCoder (commit `b879ac2`) | `code/qlscout/experiments/data/gt_python.csv` |
| Ai tạo | tác giả benchmark | luật AST của nhóm (`reviewer = ast-rule` ở cả 227 dòng) |
| Cách tạo | các phương thức liên quan đến bản vá; 972/989 dòng của D-QLC ghi commit là một commit sửa lỗi | mọi hàm không phải test bị bản vá sửa |
| Người kiểm tra | không có thông tin | không có |

## 2. Đo mức chồng lấp của nhãn Java với ΔV

**Cách đo.** Script `Evidence/scripts/gt_overlap_java.py` dựng lại ΔV đúng như `qlscout.prepare`:
- P⁺ là commit sửa lỗi mới nhất; P⁻ là `buggy_commit`, hoặc cha của commit sửa lỗi đầu tiên.
- Diff P⁻..P⁺ chỉ lấy các tệp Java không phải test mà chính các commit sửa lỗi có sửa.
- Bộ lọc tệp và bộ phân tích diff là của `qlscout`.

Một phương thức có nhãn được tính là **trong ΔV** khi tệp của nó thuộc ΔV và khoảng dòng `[method_start, method_end]`
chạm một dòng thay đổi ở P⁻ hoặc P⁺. Dữ liệu được lấy qua GitHub API ngày 17/12/2026, đủ 161/161 CVE của D-QLC.

### Kết quả (`Evidence/data/gt_overlap_java_summary.json`)

| Chỉ số | Giá trị |
|---|---|
| Dòng nhãn | 989 (980 có khoảng dòng) |
| Nhãn nằm trong ΔV | **634/980 (64,7 %)** |
| Nhãn không phải test nằm trong ΔV | **634/816 (77,7 %)** |
| Nhãn là phương thức test (ΔV loại test theo định nghĩa) | 164 (16,6 %) |
| Nhãn thuộc tệp trong ΔV nhưng khoảng dòng không chạm dòng thay đổi | 142 |
| Nhãn thuộc tệp ngoài ΔV | 40 |
| Tệp trong ΔV có chứa ít nhất một phương thức có nhãn | 319/427 (74,7 %) |
| CVE có ít nhất một nhãn trong ΔV | 148/161 |
| CVE có mọi nhãn (có khoảng dòng) trong ΔV | 62/161 |
| CVE có nhãn nhưng không nhãn nào trong ΔV | 11 |
| CVE không có nhãn | 2 |

**Kiểm tay một trường hợp lệch** (CVE-2014-3656, `UriUtils.getOrigin`, dòng 14–16 ở P⁺):
- bản vá chỉ sửa trường `originPattern` ở dòng 11;
- benchmark gắn nhãn cho phương thức sử dụng trường đó, dù phương thức này không bị sửa.

Trong 142 nhãn lệch kiểu này, 125 nhãn gắn với chính commit P⁺, nên không phải do lệch phiên bản số dòng.

### Diễn giải

- **Nhãn Java phụ thuộc mạnh vào bản vá nhưng không trùng ΔV.** Gần 4/5 nhãn không phải test nằm trong ΔV. Phần còn lại
  là các phương thức không bị sửa nằm trong tệp bị sửa, hoặc trong tệp khác.
- **Về độ chính xác:** một truy vấn qua H2, H3 chạm ΔV, mà phần lớn nhãn lại nằm trong ΔV, nên độ chính xác 86,5 % trên
  D-QLC một phần đến từ sự trùng lặp này. Con số đó **không** đo khả năng phát hiện lỗi ngoài vùng bản vá. Script chưa đo
  tỉ lệ callable trong ΔV có nhãn, vì cần danh sách callable bị sửa lấy từ database CodeQL.
- **Về so sánh với phương pháp khác:** PatchSig và QLCoder cũng dựa vào bản vá, nên so sánh vẫn công bằng giữa chúng.
  CodeQL-SE và LLM-OneShot không dùng ΔV, nên bị bất lợi trên nhãn này; bài báo đã nêu điều này trong mục đe dọa tính
  hợp lệ.

## 3. Python

Nhãn được sinh từ chính các hàm bị bản vá sửa, nên trùng ΔV gần như hoàn toàn. Kết quả Python vì vậy là **thăm dò** ở
mọi tài liệu (bài báo, tiểu luận, slide).

## 4. Việc chưa làm

| Việc | Phương án | Thời hạn |
|---|---|---|
| Gán nhãn Python độc lập | 2 người gán nhãn, không xem ΔV và đầu ra của QLScout; đo Cohen's kappa; phân xử chỗ bất đồng (Phương án 2, P2.2) | trước 20/04/2027 (thông báo vòng 1 ISSTA) |
| Chấm lại theo hai tập "nhãn trong ΔV" và "nhãn ngoài ΔV" | dùng `gt_overlap_java_rows.csv`; cần các truy vấn được chấp nhận theo từng CVE (thư mục chạy) | cùng đợt P2.2 |
| Đánh giá Java trên nhãn không lấy từ bản vá | chọn các CVE có PoC hoặc báo cáo khai thác để xác định phương thức có lỗi mà không dựa vào diff | sau ISSTA (Research/BLUEPRINT, RQ-A) |

## 5. Tái lập

```bash
python Evidence/scripts/gt_overlap_java.py --qlcoder /path/to/qlcoder --out Evidence/data
```

Script cần `gh` CLI đã đăng nhập (chỉ đọc repo công khai), khoảng 2.000 lượt gọi API. Phản hồi API được lưu cache trong
`~/.cache/qlscout-gt-overlap`.
