# Nhãn tham chiếu và mức độc lập với bản vá

**Tiêu chí Success:** truy vấn báo một đường đi kết thúc trong một phương thức có lỗi theo nhãn trên P⁻ và không báo
trên P⁺.

Ràng buộc chấp nhận H2 và H3 đòi đường đi chạm vùng thay đổi ΔV, gồm các callable bị bản vá sửa (không tính test).

**Câu hỏi cần kiểm:** khi nhãn trùng ΔV, một phần Success có thể đến từ cách xây dựng thay vì từ phương pháp. Rủi ro này
áp dụng cho mọi phương pháp dựa trên bản vá (QLScout, QLCoder, PatchSig), không riêng QLScout. Tài liệu này đo mức trùng
và kiểm kết quả trên các CVE có nhãn nằm ngoài ΔV.

## 1. Lập luận: vì sao chọn nhãn này và ràng buộc này

Phần này nêu hai lựa chọn thiết kế và lý do chúng hợp lý. Các mục sau đo xem lý do đó đứng vững đến đâu.

### 1.1. Dùng nhãn của CWE-Bench-Java, bộ nhãn QLCoder dùng để chấm

**Đây không phải nhãn duy nhất có thể dùng.** Nhãn tham chiếu cho "phương thức có lỗi" của một CVE luôn phụ thuộc vào
người gán nhãn. Một bộ nhãn độc lập với bản vá, ví dụ dựa trên PoC, sẽ cho thêm một góc nhìn khác (§5). Dù vậy, đây là
lựa chọn đúng hướng cho mục tiêu của bài báo, vì bốn lý do:

1. **Nhãn có nguồn gốc bên ngoài và đã được dùng ở hội nghị.** Nhãn do tác giả CWE-Bench-Java gán (IRIS, ICLR 2025) và
   được QLCoder (ICLR 2026) dùng lại nguyên vẹn để chấm. Nhóm không tự gán và không sửa nhãn Java nào, nên không thể chỉnh
   nhãn cho hợp với QLScout.
2. **So sánh trực tiếp được với kết quả đã công bố.** QLCoder công bố kết quả theo từng CVE trên chính bộ nhãn này, chấm
   bằng truy vấn vị trí của chính QLCoder. Dùng cùng nhãn và cùng bộ chấm (đã tái lập nhãn của QLCoder trên ba CVE hiệu
   chỉnh), nên con số của QLScout và QLCoder được đo bằng cùng một thước. Đổi sang bộ nhãn khác sẽ mất phép so sánh này,
   vì không chạy lại được QLCoder với cùng mô hình và oracle.
3. **Bộ nhãn khớp với bài toán.** Bài toán là sinh truy vấn từ một CVE và bản vá của nó, với tiêu chí hai phiên bản (báo
   trên P⁻, im lặng trên P⁺). Nhãn chỉ ra nơi người viết benchmark coi là có lỗi trong chính cặp phiên bản đó, nên đúng
   là đại lượng bài toán cần đo.
4. **Nhãn không phải là ΔV.** Nhãn trùng ΔV ở mức cao nhưng không hoàn toàn (77,7 % nhãn không phải test, §3). Bộ chấm
   dùng nhãn, không dùng ΔV, nên một truy vấn qua H2, H3 vẫn có thể bị chấm sai: QLScout có 7 false accept trên D-QLC,
   đều là truy vấn chạm ΔV nhưng không kết thúc ở phương thức có nhãn.

Vì vậy kết luận Java được phát biểu đúng phạm vi: "đúng theo nhãn của benchmark mà QLCoder dùng". Bài báo không khẳng
định gì về nhãn độc lập với bản vá.

### 1.2. H2, H3 là ràng buộc thu hẹp không gian tìm kiếm, không loại bỏ nghiệm

**Dựa vào bản vá là chuyện thường gặp ở các phương pháp cùng loại.** Bài toán vốn được định nghĩa từ một bản vá. Các
công trình liên quan đều dùng bản vá để giới hạn không gian:
- MVP, MOVERY, FIRE, Patch2QL rút chữ ký lỗi từ các dòng bản vá sửa (baseline PatchSig của bài báo theo hướng này);
- VulFix2Rule, TyPatch coi bản vá là đặc tả rồi kiểm luật trên hai phiên bản;
- QLCoder đưa diff vào prompt (`filter_nodes_by_diff`) và dùng tiêu chí hai phiên bản.

Điểm khác của QLScout là ràng buộc này được phát biểu tường minh (H2, H3) và kiểm bằng lượt chạy CodeQL thật, thay vì
nằm ẩn trong prompt hoặc trong chữ ký.

**H2, H3 chỉ là tiêu chí hai phiên bản giới hạn trên ΔV** (bài báo, `tab:constraints`):
- H2: có đường đi chạm ΔV trên P⁻;
- H3: không còn đường đi chạm ΔV trên P⁺.

Lấy F là tập truy vấn thỏa tiêu chí hai phiên bản, và F_Δ ⊆ F là các truy vấn có đường đi cần thiết chạm ΔV. H2, H3 giới
hạn tìm kiếm trong F_Δ. Phần bị bỏ đi, F \ F_Δ, gồm các truy vấn có đường đi đổi giữa P⁻ và P⁺ mà không đi qua callable
nào bị sửa. Phần này nhỏ, vì một đường đi nằm hoàn toàn trong code không bị sửa thường vẫn còn nguyên trên P⁺, nên
không thỏa tiêu chí hai phiên bản. Ngoại lệ là bản vá không sửa thân callable nào, ví dụ chỉ sửa trường, annotation hoặc
cấu hình. Các trường hợp đó được báo riêng là `flagged`, tách khỏi trường hợp H2, H3 từ chối truy vấn (§3). Quan hệ chạm `arg` cũng
giữ lại trường hợp bản vá chỉ sửa một hàm kiểm tra được gọi trên đường đi.

**Ràng buộc là "chạm", không phải "kết thúc trong ΔV".** Đường đi chỉ cần qua một callable bị sửa, còn điểm cuối (sink)
có thể nằm ngoài ΔV. Vì vậy các nhãn ngoài ΔV vẫn với tới được. Trên các CVE có ΔV khác rỗng mà mọi nhãn đều nằm ngoài
ΔV, QLScout (LLM) vẫn đạt Success ở CVE-2021-4178 và CVE-2025-1584 (§3, chưa kiểm tay SARIF).

**Lợi ích của việc thu hẹp:**
- **Tính khả thi.** Không gian truy vấn taint trên toàn chương trình là quá lớn. Giới hạn theo ΔV biến nó thành một dàn
  hữu hạn có cấu trúc: H2 đóng hướng lên, H3 đóng hướng xuống, và các giả thuyết bị loại theo hai tính chất này không
  bao giờ là nghiệm khả thi (bài báo, mục Lattice).
- **Ít báo động.** Truy vấn được chấp nhận báo ít cảnh báo hơn và chính xác hơn so với kết quả công bố của QLCoder
  (`tab:alerts`).
- **Dùng được độc lập.** Khi làm bộ kiểm cho một agent LLM, H2, H3, S1 giảm false accept từ 12 xuống 3 (p_H = 0,035).

**Cái giá và cách đo cái giá.** Thu hẹp không gian theo ΔV khiến một phần độ chính xác có thể đến từ việc nhãn trùng
ΔV. Rủi ro này chung cho mọi phương pháp dựa trên bản vá, và ở QLCoder còn lớn hơn vì QLCoder thấy nhãn trong vòng lặp
(§3, "Cách các phương pháp dựa trên bản vá dùng nhãn"). Mức trùng đã được đo ở §3. Ablation bỏ ràng buộc chạm ΔV và việc
chấm riêng theo nhãn trong và ngoài ΔV nằm trong §5.

## 2. Nguồn nhãn

| | Java (D-test-J, D-QLC) | Python (D-test-P) |
|---|---|---|
| Tệp | `data/fix_info.csv` của CWE-Bench-Java, phân phối kèm QLCoder (commit `b879ac2`) | `code/qlscout/experiments/data/gt_python.csv` |
| Ai tạo | tác giả benchmark | luật AST của nhóm (`reviewer = ast-rule` ở cả 227 dòng) |
| Cách tạo | các phương thức liên quan đến bản vá; 972/989 dòng của D-QLC ghi commit là một commit sửa lỗi | mọi hàm không phải test bị bản vá sửa |
| Người kiểm tra | không có thông tin | không có |

## 3. Đo mức chồng lấp của nhãn Java với ΔV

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

## 4. Python

Nhãn được sinh từ chính các hàm bị bản vá sửa, nên trùng ΔV gần như hoàn toàn. Kết quả Python vì vậy là **thăm dò** ở
mọi tài liệu (bài báo, tiểu luận, slide).

## 5. Việc chưa làm

| Việc | Phương án | Thời hạn |
|---|---|---|
| Gán nhãn Python độc lập | 2 người gán nhãn, không xem ΔV và đầu ra của QLScout; đo Cohen's kappa; phân xử chỗ bất đồng (Phương án 2, P2.2) | trước 20/04/2027 (thông báo vòng 1 ISSTA) |
| Chấm lại theo hai tập "nhãn trong ΔV" và "nhãn ngoài ΔV" | dùng `gt_overlap_java_rows.csv`; cần các truy vấn được chấp nhận theo từng CVE (thư mục chạy) | cùng đợt P2.2 |
| Kiểm tay hai Success có nhãn ngoài ΔV | mở SARIF hoặc truy vấn được chấp nhận của CVE-2021-4178 và CVE-2025-1584 (output Kaggle, run `main_llm`); xác nhận đường đi chạm ΔV và kết thúc ở phương thức có nhãn | trước khi trích dẫn trong bài báo |
| Xác định lý do flagged của CVE-2025-27818 | xem `result.json` của run; nếu bản vá chỉ sửa trường, cân nhắc ánh xạ trường bị sửa về callable khởi tạo hoặc callable dùng trường | cùng đợt P2.2 |
| Ablation bỏ ràng buộc chạm ΔV của H2, H3 | chạy lại D-QLC với H2, H3 không đòi chạm ΔV; so Success và số truy vấn được chấp nhận | cùng đợt P2.2 |
| Đánh giá Java trên nhãn không lấy từ bản vá | chọn các CVE có PoC hoặc báo cáo khai thác để xác định phương thức có lỗi mà không dựa vào diff | sau ISSTA (Research/BLUEPRINT, RQ-A) |

## 6. Tái lập

```bash
python Evidence/scripts/gt_overlap_java.py --qlcoder /path/to/qlcoder --out Evidence/data
```

Script cần `gh` CLI đã đăng nhập (chỉ đọc repo công khai), khoảng 2.000 lượt gọi API. Phản hồi API được lưu cache trong
`~/.cache/qlscout-gt-overlap`.
