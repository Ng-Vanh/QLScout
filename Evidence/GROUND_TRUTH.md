# Nhãn tham chiếu và mức độc lập với bản vá

**Tiêu chí Success:** truy vấn báo một đường đi kết thúc trong một phương thức có lỗi theo nhãn trên P⁻ và không báo
trên P⁺.

Ràng buộc chấp nhận H2 và H3 đòi đường đi chạm vùng thay đổi ΔV, gồm các callable bị bản vá sửa (không tính test).

**Câu hỏi cần kiểm:** khi nhãn trùng ΔV, một phần Success có thể đến từ cách xây dựng thay vì từ phương pháp. Rủi ro này
áp dụng cho mọi phương pháp dựa trên bản vá (QLScout, QLCoder, PatchSig), không riêng QLScout. Tài liệu này đo mức trùng
và kiểm kết quả trên các CVE có nhãn nằm ngoài ΔV.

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

### Kết quả trên các CVE có nhãn ngoài ΔV

Đối chiếu 11 CVE "có nhãn nhưng không nhãn nào trong ΔV" với kết quả cuối của hai lần chạy chính
(`code/qlscout/experiments/results/kaggle_units.json`, run `main_nollm` và `main_llm`) và kết quả công bố của QLCoder
(`iclr-2026-results/QLCoder.csv` trong repo QLCoder).

| CVE | Tệp trong ΔV | Nhãn / có khoảng dòng | QLScout-NoLLM | QLScout (LLM) | QLCoder |
|---|---|---|---|---|---|
| CVE-2019-0222 | 0 | 2/2 | flagged | flagged | ✗ |
| CVE-2021-29425 | 0 | 2/2 | flagged | flagged | ✗ |
| CVE-2023-29201 | 0 | 2/2 | flagged | flagged | ✗ |
| CVE-2025-27818 | 1 | 3/3 | flagged | flagged | ✗ |
| CVE-2021-4178 | 1 | 1/1 | refused | **Success** | ✓ |
| CVE-2025-1584 | 1 | 1/1 | refused | **Success** | ✓ |
| CVE-2023-32070 | 1 | 27/27 | refused | refused | ✓ |
| CVE-2023-34468 | 3 | 4/4 | refused | refused | ✗ |
| CVE-2019-0225 | 1 | 1/0 | refused | Success | ✓ |
| CVE-2022-25842 | 1 | 1/0 | Success | Success | ✓ |
| CVE-2023-33962 | 2 | 1/0 | refused | refused | ✗ |

- **Chỉ 8/11 CVE thật sự có nhãn ngoài ΔV.** Ba dòng cuối có nhãn nhưng không có khoảng dòng, nên không đo được nhãn có
  nằm trong ΔV hay không.
- **4/8 CVE bị `flagged` vì ΔV rỗng** (`search.py`: "diff has no non-test source change" hoặc "no changed callable found
  in either database"). QLScout dừng trước khi tìm kiếm, nên H2, H3 chưa được xét. QLCoder cũng thất bại cả 4. Đây là
  hạn chế của bước dựng ΔV, không phải của ràng buộc chạm ΔV. CVE-2025-27818 có 1 tệp trong ΔV nhưng vẫn bị flagged,
  nhiều khả năng bản vá không sửa callable nào (ví dụ chỉ sửa trường); chưa xác nhận.
- **Trên 4 CVE có ΔV khác rỗng, QLScout (LLM) đạt 2/4** (CVE-2021-4178, CVE-2025-1584); bản NoLLM đạt 0/4. Cả hai CVE đạt
  đều có đúng 1 nhãn nằm ngoài ΔV, tức đường đi chạm ΔV rồi kết thúc ở một phương thức không bị sửa. Chưa kiểm tay SARIF
  của hai trường hợp này.
- So với các CVE còn lại: QLScout (LLM) 4/11 so với 41/149, QLScout-NoLLM 1/11 so với 37/149, QLCoder 5/11 so với 78/150.
  Với n = 11, không kết luận thống kê được theo hướng nào.

### Cách các phương pháp dựa trên bản vá dùng nhãn

Kiểm trong code QLCoder (commit `b879ac2`):

| | QLScout | QLCoder |
|---|---|---|
| Dùng diff | ràng buộc H2, H3: đường đi phải chạm ΔV | làm ngữ cảnh trong prompt (`ast_extraction.py`, `filter_nodes_by_diff`); không lọc đường đi theo diff |
| Dùng nhãn khi sinh truy vấn | không | **có**: `fix_info.csv` là điều kiện dừng (`ql_agent.py`, `_is_iteration_successful`) và là phản hồi mỗi vòng, kèm tên các phương thức có nhãn đã chạm và "Missed target methods (focus on these)" (`ql_agent.py`, `_generate_feedback`) |
| Đường đi được tính trúng khi | **kết thúc** ở phương thức có nhãn | **đi qua** một phương thức có nhãn bất kỳ (`evaluation.py`, `_extract_code_flow_passing_methods`) |

Điều kiện dừng của QLCoder trùng với tiêu chí chấm Success, nên QLCoder tối ưu thẳng trên nhãn dùng để chấm, kể cả các
nhãn nằm ngoài ΔV. QLScout chỉ dùng ΔV và không nhìn nhãn khi sinh truy vấn. Chưa đối chiếu với phần mô tả trong bài báo
QLCoder.

### Diễn giải

- **Nhãn Java phụ thuộc mạnh vào bản vá nhưng không trùng ΔV.** Gần 4/5 nhãn không phải test nằm trong ΔV. Phần còn lại
  là các phương thức không bị sửa nằm trong tệp bị sửa, hoặc trong tệp khác.
- **Về độ chính xác:** một truy vấn qua H2, H3 chạm ΔV, mà phần lớn nhãn lại nằm trong ΔV, nên độ chính xác 86,5 % trên
  D-QLC có thể được hưởng lợi từ sự trùng lặp này. Mức đóng góp đó **chưa được đo**: chưa chấm riêng tập nhãn trong ΔV và
  tập nhãn ngoài ΔV. Trên các CVE có nhãn hoàn toàn ngoài ΔV và ΔV khác rỗng, QLScout (LLM) đạt 2/4, nên phương pháp có
  phát hiện được lỗi ngoài vùng bản vá, nhưng mẫu quá nhỏ để ước lượng tỉ lệ. Script cũng chưa đo tỉ lệ callable trong ΔV
  có nhãn, vì cần danh sách callable bị sửa lấy từ database CodeQL.
- **Về so sánh với QLCoder và PatchSig:** cả ba đều dựa vào bản vá và chấm trên cùng nhãn. Trong ba phương pháp, QLScout
  dùng ít thông tin về nhãn nhất: không nhìn nhãn khi sinh truy vấn, và tiêu chí Success chặt hơn (đường đi phải kết thúc
  ở phương thức có nhãn). So sánh vì vậy không thiên vị QLScout. Riêng QLCoder được thấy nhãn trong vòng lặp, nên kết quả
  công bố của QLCoder là cận trên có lợi cho QLCoder.
- **Về so sánh với các phương pháp không dùng bản vá:** CodeQL-SE và LLM-OneShot không dùng ΔV, nên bị bất lợi trên nhãn
  này; bài báo đã nêu điều này trong mục đe dọa tính hợp lệ.
- **ΔV rỗng là một chế độ thất bại riêng** (`flagged`): 7/160 CVE của D-QLC có kết quả cuối ở cả hai lần chạy chính,
  trong đó 4 CVE thuộc nhóm nhãn ngoài ΔV ở trên. Cần báo riêng, không gộp với việc H2, H3 từ chối truy vấn.

## 3. Python

Nhãn được sinh từ chính các hàm bị bản vá sửa, nên trùng ΔV gần như hoàn toàn. Kết quả Python vì vậy là **thăm dò** ở
mọi tài liệu (bài báo, tiểu luận, slide).

## 4. Việc chưa làm

| Việc | Phương án | Thời hạn |
|---|---|---|
| Gán nhãn Python độc lập | 2 người gán nhãn, không xem ΔV và đầu ra của QLScout; đo Cohen's kappa; phân xử chỗ bất đồng (Phương án 2, P2.2) | trước 20/04/2027 (thông báo vòng 1 ISSTA) |
| Chấm lại theo hai tập "nhãn trong ΔV" và "nhãn ngoài ΔV" | dùng `gt_overlap_java_rows.csv`; cần các truy vấn được chấp nhận theo từng CVE (thư mục chạy) | cùng đợt P2.2 |
| Kiểm tay hai Success có nhãn ngoài ΔV | mở SARIF hoặc truy vấn được chấp nhận của CVE-2021-4178 và CVE-2025-1584 (output Kaggle, run `main_llm`); xác nhận đường đi chạm ΔV và kết thúc ở phương thức có nhãn | trước khi trích dẫn trong bài báo |
| Xác định lý do flagged của CVE-2025-27818 | xem `result.json` của run; nếu bản vá chỉ sửa trường, cân nhắc ánh xạ trường bị sửa về callable khởi tạo hoặc callable dùng trường | cùng đợt P2.2 |
| Ablation bỏ ràng buộc chạm ΔV của H2, H3 | chạy lại D-QLC với H2, H3 không đòi chạm ΔV; so Success và số truy vấn được chấp nhận | cùng đợt P2.2 |
| Đánh giá Java trên nhãn không lấy từ bản vá | chọn các CVE có PoC hoặc báo cáo khai thác để xác định phương thức có lỗi mà không dựa vào diff | sau ISSTA (Research/BLUEPRINT, RQ-A) |

## 5. Tái lập

```bash
python Evidence/scripts/gt_overlap_java.py --qlcoder /path/to/qlcoder --out Evidence/data
```

Script cần `gh` CLI đã đăng nhập (chỉ đọc repo công khai), khoảng 2.000 lượt gọi API. Phản hồi API được lưu cache trong
`~/.cache/qlscout-gt-overlap`.
