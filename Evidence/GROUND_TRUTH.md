# Nhãn tham chiếu và mức độc lập với bản vá

**Tiêu chí Success:** trên P⁻, truy vấn báo ít nhất một đường đi **đi qua** một phương thức có lỗi theo nhãn; trên P⁺,
không đường đi nào như vậy. `score_sarif` (`code/qlscout/eval.py`) lấy phương thức của **mọi vị trí** trên đường đi, không
chỉ của điểm cuối, giống cách QLCoder chấm.

Ràng buộc chấp nhận H2 và H3 đòi đường đi chạm vùng thay đổi ΔV, gồm các callable bị bản vá sửa (không tính test).

Bản trước của tài liệu này viết "kết thúc trong" phương thức có nhãn. Điều đó sai so với mã và đã được sửa (23/12/2026).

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
   dùng nhãn, không dùng ΔV, nên một truy vấn qua H2, H3 vẫn có thể bị chấm sai: QLScout có 7 false accept trên D-QLC.
   Ở 6 ca, không đường nào trên P⁻ đi qua phương thức có nhãn; ở ca còn lại (CVE-2023-31126), vẫn còn đường trên P⁺ đi
   qua một phương thức có nhãn (§3, "Mở SARIF của bảy false accept").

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

**Ràng buộc và bộ chấm đều xét "đi qua".** H2 đòi đường đi qua một callable bị sửa; bộ chấm đòi đường đi qua một phương
thức có nhãn. Về nguyên tắc một đường có thể đi qua cả hai, nên nhãn ngoài ΔV vẫn với tới được, nhưng **chưa có ca nào xác
nhận điều này**: hai ca từng được dẫn làm ví dụ (CVE-2021-4178, CVE-2025-1584) thật ra có nhãn nằm trong ΔV (§3).

**Lợi ích của việc thu hẹp:**
- **Tính khả thi.** Không gian truy vấn taint trên toàn chương trình là quá lớn. Giới hạn theo ΔV biến nó thành một dàn
  hữu hạn có cấu trúc: H2 đóng hướng lên, H3 đóng hướng xuống, và các giả thuyết bị loại theo hai tính chất này không
  bao giờ là nghiệm khả thi (bài báo, mục Lattice).
- **Ít báo động.** Truy vấn được chấp nhận báo ít cảnh báo hơn và chính xác hơn so với kết quả công bố của QLCoder
  (`tab:alerts`).
- **Dùng được độc lập.** Khi làm bộ kiểm cho một agent LLM, H2, H3, S1 giảm false accept từ 12 xuống 3 (p_H = 0,035).

**Cái giá và cách đo cái giá.** Thu hẹp không gian theo ΔV khiến một phần độ chính xác có thể đến từ việc nhãn trùng
ΔV. Rủi ro này chung cho mọi phương pháp dựa trên bản vá, và ở QLCoder còn lớn hơn vì QLCoder thấy nhãn trong vòng lặp
(§3, "Cách các phương pháp dựa trên bản vá dùng nhãn"). Mức trùng và kết quả tách theo vị trí của nhãn đã được đo ở §3. Ablation bỏ ràng buộc chạm ΔV
nằm trong §5.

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

- **Nhiều nhất 6/11 CVE thật sự có nhãn ngoài ΔV.** Ba dòng cuối có nhãn nhưng không có khoảng dòng, nên phép đo theo dòng
  không kết luận được. CVE-2021-4178 và CVE-2025-1584 bị phép đo xếp nhầm (xem dưới).
- **4 CVE bị `flagged` vì ΔV rỗng** (`search.py`: "diff has no non-test source change" hoặc "no changed callable found
  in either database"). QLScout dừng trước khi tìm kiếm, nên H2, H3 chưa được xét. QLCoder cũng thất bại cả 4. Đây là
  hạn chế của bước dựng ΔV, không phải của ràng buộc chạm ΔV. CVE-2025-27818 có 1 tệp trong ΔV nhưng vẫn bị flagged:
  `result.json` ghi "no changed callable found in either database". Bản vá chỉ sửa giá trị của hằng
  `JaasUtils.DISALLOWED_LOGIN_MODULES_DEFAULT` (thêm `LdapLoginModule`), không sửa thân callable nào.
- **CVE-2021-4178 và CVE-2025-1584 thật ra có nhãn trong ΔV** (đính chính 24/12/2026, sau khi mở `delta.json` và SARIF):
  - CVE-2021-4178: bản vá sửa `Serialization.unmarshalYaml` (dòng 298–303 ở P⁻), đúng phương thức có nhãn. Benchmark ghi
    khoảng dòng 1249–1271 cho nhãn này, nên phép đo theo dòng báo "ngoài ΔV". Cả 4 đường P⁻ đi qua phương thức này và
    kết thúc trong đó (dòng 300).
  - CVE-2025-1584: bản vá sửa `StaticMappings.find` (dòng 68–97 ở P⁻), đúng phương thức có nhãn. Đường dẫn của nhãn thiếu
    tiền tố `solon-projects/`, nên phép đo coi là tệp khác. 33/52 đường P⁻ đi qua phương thức này; các đường đó kết thúc ở
    `ClassPathStaticRepository` và `ExtendStaticRepository`. Trên P⁺ không đường nào đi qua `find`.
- **Hệ quả:** nhận định cũ "QLScout đạt 2/4 trên các CVE có nhãn ngoài ΔV" bị rút lại. Chỉ còn CVE-2023-32070 và
  CVE-2023-34468 có ΔV khác rỗng và nhãn ngoài ΔV; QLScout từ chối cả hai. Bộ chấm không bị ảnh hưởng, vì nó so theo tên lớp,
  tên phương thức và các biến thể đường dẫn, không dùng khoảng dòng của nhãn. Các tỉ lệ chồng lấp ở bảng trên đo theo dòng, nên có
  thể **thấp hơn thực tế**; chưa đo lại toàn bộ theo tên.
- So với các CVE còn lại: QLScout (LLM) 4/11 so với 41/149, QLScout-NoLLM 1/11 so với 37/149, QLCoder 5/11 so với 78/150.
  Với n = 11, không kết luận thống kê được theo hướng nào.

### Kết quả tách theo vị trí của nhãn

`Evidence/scripts/label_strata.py` chia 160 CVE của D-QLC theo số nhãn (không tính test) nằm trong ΔV. Mỗi ô là số truy vấn
đúng / số truy vấn được chấp nhận (`Evidence/data/label_strata.json`).

| Nhãn của CVE | Số CVE | QLScout (LLM) | QLScout-NoLLM | QLScout+Agent | PatchSig |
|---|---:|---:|---:|---:|---:|
| mọi nhãn trong ΔV | 89 | 29/34 | 26/30 | 66/77 | 53/89 |
| một phần trong ΔV | 58 | 12/14 | 11/15 | 40/45 | 30/58 |
| không nhãn nào trong ΔV | 6 | 2/2 | 0/0 | 2/2 | 2/5 |
| nhãn không có khoảng dòng | 3 | 2/2 | 1/1 | 2/3 | 2/3 |
| không có nhãn | 4 | 0/0 | 0/0 | 0/0 | 0/2 |

Precision của QLScout ở nhóm "mọi nhãn trong ΔV" (29/34) và nhóm "một phần" (12/14) gần bằng nhau. Hai nhóm có nhãn hoàn
toàn ngoài ΔV hoặc không có khoảng dòng chỉ có 2 truy vấn mỗi nhóm, **quá nhỏ để kết luận**. Hai truy vấn ở dòng "không nhãn nào
trong ΔV" chính là CVE-2021-4178 và CVE-2025-1584, có nhãn trong ΔV khi so theo tên. Bảng giữ cách đo theo dòng để tái lập
được từ tệp có sẵn; ảnh hưởng của nhãn ngoài ΔV vì vậy **vẫn chưa đo được**.

### Kết quả tách theo barrier

Nguồn: `result.json` và `gt.json` của 52 truy vấn, lấy từ output của job cuối cùng của run `main_llm`
(`Evidence/data/accepted_queries.csv`, có tên job từng dòng). Tính lại: `Evidence/scripts/accepted_queries.py`.

| Truy vấn được chấp nhận (D-QLC) | Số truy vấn | Đúng | Precision (Wilson 95 %) |
|---|---:|---:|---:|
| có barrier (qua H4, H5 thật) | 16 | 16 | 100 % [81; 100] |
| không có barrier (H4, H5 đúng hiển nhiên) | 36 | 29 | 80,6 % [65; 90] |

Cả 7 false accept đều không có barrier. Chênh lệch cùng chiều với vai trò của H4 nhưng **chưa có ý nghĩa thống kê** (Fisher
p = 0,085), và đây là phép so quan sát: hai nhóm khác nhau về loại bản vá. Ngoài D-QLC, trong D-test-J có một truy vấn có barrier
bị chấm sai (CVE-2025-24961), nên không được nói truy vấn có barrier luôn đúng.

### Mở SARIF của bảy false accept

SARIF lấy từ output của job cuối cùng; các đường đi và ΔV rút gọn ở `Evidence/data/sarif_review.json`.

| CVE (CWE) | Đường được báo trên P⁻ | Trên P⁺ | Vì sao sai theo nhãn |
|---|---|---|---|
| CVE-2017-14735 (79) | `Policy.getDocumentElementFromSource` → `DocumentBuilder.parse` | phương thức bị xóa | luồng XML, không phải lỗi XSS; không qua nhãn |
| CVE-2020-2261 (78) | tham số của `PerfectoBuildWrapper.getTunnelId` → `Runtime.exec` (`bash -c`) và `IOException` | phương thức bị xóa | không qua nhãn; nhãn không có `getTunnelId`, dù luồng tới `Runtime.exec` phù hợp với CWE-78 |
| CVE-2023-37582 (94) | `registerBrokerWithFilterServer` → `HashMap.put` | phương thức bị xóa | luồng đăng ký broker, không liên quan `updateConfig` |
| CVE-2025-30067 (94) | `JdbcUtils.checkConnectionParameter` → `createDataSource` | lớp chuyển sang module và package khác | không qua nhãn; truy vấn gọi tên cũ nên im lặng |
| CVE-2025-49656 (22) | `FusekiWebapp.datasetNameToConfigurationFile` → `generateConfigurationFilename` | phương thức bị xóa | dừng ở lời gọi, không vào phương thức có nhãn |
| CVE-2021-30181 (94) | `URL.getParameter` → `FileOutputStream` trong `AbortPolicyWithReport` | không còn đường nào | **trùng tên**: xem dưới |
| CVE-2023-31126 (79) | `isAttributeAllowed`, `isAllowedValue` → `Matcher.find` | luồng qua `isAttributeAllowed` mất, 3 đường qua `isAllowedValue` còn | `isAllowedValue` có nhãn nhưng không thuộc callable bị sửa, nên H3 không xét |

- **5/7 ca im lặng vì code bị xóa hoặc chuyển chỗ**, không phải vì có check mới. Đây là đúng rủi ro tái cấu trúc của các truy vấn
  không có barrier.
- **CVE-2021-30181 là lỗi cài đặt của quan hệ chạm.** ΔV được so theo tên đầy đủ của callable (`deltaName`, `diff.py`), mà CodeQL
  đặt mọi lớp ẩn danh cùng tên `<anonymous class>`. Bản vá thêm một `run` ẩn danh trong `ScriptRouter`, nên `run` ẩn danh
  trong `AbortPolicyWithReport` cũng được coi là thuộc ΔV. Trong 34 CVE được chấp nhận còn giữ bảng ΔV, 6 CVE có tên ẩn danh
  trong ΔV; chưa đo bao nhiêu CVE bị ảnh hưởng. Cách sửa: so cả tệp lẫn tên. Mã chưa sửa, vì sửa thì phải chạy lại thực nghiệm.

### Cách các phương pháp dựa trên bản vá dùng nhãn

Kiểm trong code QLCoder (commit `b879ac2`):

| | QLScout | QLCoder |
|---|---|---|
| Dùng diff | ràng buộc H2, H3: đường đi phải chạm ΔV | làm ngữ cảnh trong prompt (`ast_extraction.py`, `filter_nodes_by_diff`); không lọc đường đi theo diff |
| Dùng nhãn khi sinh truy vấn | không | **có**: `fix_info.csv` là điều kiện dừng (`ql_agent.py`, `_is_iteration_successful`) và là phản hồi mỗi vòng, kèm tên các phương thức có nhãn đã chạm và "Missed target methods (focus on these)" (`ql_agent.py`, `_generate_feedback`) |
| Đường đi được tính trúng khi | **đi qua** một phương thức có nhãn bất kỳ (`eval.py`, `score_sarif`) | **đi qua** một phương thức có nhãn bất kỳ (`evaluation.py`, `_extract_code_flow_passing_methods`) |

Điều kiện dừng của QLCoder trùng với tiêu chí chấm Success, nên QLCoder tối ưu thẳng trên nhãn dùng để chấm, kể cả các
nhãn nằm ngoài ΔV. QLScout chỉ dùng ΔV và không nhìn nhãn khi sinh truy vấn. Chưa đối chiếu với phần mô tả trong bài báo
QLCoder.

### Diễn giải

- **Nhãn Java phụ thuộc mạnh vào bản vá nhưng không trùng ΔV.** Gần 4/5 nhãn không phải test nằm trong ΔV. Phần còn lại
  là các phương thức không bị sửa nằm trong tệp bị sửa, hoặc trong tệp khác.
- **Về độ chính xác:** một truy vấn qua H2, H3 chạm ΔV, mà phần lớn nhãn lại nằm trong ΔV, nên độ chính xác 86,5 % trên
  D-QLC có thể được hưởng lợi từ sự trùng lặp này. Kết quả tách theo vị trí của nhãn (bảng trên) chưa đủ mẫu để ước
  lượng mức đóng góp đó, và không truy vấn được chấp nhận nào có nhãn đã xác nhận là ngoài ΔV. Script cũng chưa đo tỉ lệ callable trong ΔV
  có nhãn, vì cần danh sách callable bị sửa lấy từ database CodeQL.
- **Về so sánh với QLCoder và PatchSig:** cả ba đều dựa vào bản vá và chấm trên cùng nhãn. Tiêu chí Success của QLScout
  và QLCoder giống nhau (đi qua phương thức có nhãn). QLScout không nhìn nhãn khi sinh truy vấn, còn QLCoder được thấy nhãn
  trong vòng lặp, điều này có lợi cho QLCoder. Ngược lại, H2 và H3 xây trên ΔV, vùng trùng phần lớn với nhãn, điều này có
  lợi cho QLScout và cho agent có bộ kiểm. Tài liệu này không khẳng định so sánh nào là không thiên lệch.
- **Nhãn lấy từ bản vá có thể tự nó đã sai.** Trên dữ liệu C/C++, Risse và cộng sự (arXiv 2408.12986) cho thấy một hàm bị
  sửa có lỗi hay không thường phụ thuộc ngữ cảnh gọi; VulValidate (arXiv 2610.05103) chỉ xác nhận được 57 % nhãn bằng test
  chạy được. Nhóm không biết phép đo tương tự nào cho nhãn Java dùng ở đây, nên chỉ nêu đây là một rủi ro.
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
| Gán nhãn Python độc lập | 2 người gán nhãn, không xem ΔV và đầu ra của QLScout; đo Cohen's kappa; phân xử chỗ bất đồng (Phương án 2, P2.2) | trước 20/04/2027 |
| So ΔV theo cả tệp lẫn tên callable, rồi chạy lại các CVE có lớp ẩn danh trong ΔV | sửa `deltaName` (`diff.py`); đo số CVE đổi kết quả | cùng đợt P2.2 |
| Đo lại mức chồng lấp nhãn–ΔV theo tên phương thức | dùng `delta.json` của các lượt chạy thay cho khoảng dòng của benchmark | cùng đợt P2.2 |
| Ánh xạ trường bị sửa về callable dùng trường (CVE-2025-27818) | mở rộng ΔV cho bản vá chỉ sửa trường hoặc hằng | cùng đợt P2.2 |
| Ablation bỏ ràng buộc chạm ΔV của H2, H3 | chạy lại D-QLC với H2, H3 không đòi chạm ΔV; so Success và số truy vấn được chấp nhận | cùng đợt P2.2 |
| Đánh giá Java trên nhãn không lấy từ bản vá | chọn các CVE có PoC hoặc báo cáo khai thác để xác định phương thức có lỗi mà không dựa vào diff | sau P2.2 (Research/BLUEPRINT, RQ-A) |

## 6. Tái lập

```bash
python Evidence/scripts/gt_overlap_java.py --qlcoder /path/to/qlcoder --out Evidence/data
python Evidence/scripts/label_strata.py
python Evidence/scripts/accepted_queries.py   # tách theo barrier, đường đi trong SARIF; không cần mạng
```

Script cần `gh` CLI đã đăng nhập (chỉ đọc repo công khai), khoảng 2.000 lượt gọi API. Phản hồi API được lưu cache trong
`~/.cache/qlscout-gt-overlap`.
