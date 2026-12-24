# Kiểm toán kết quả khoa học của QLScout (nhóm M4)

Yêu cầu riêng của thầy cho nhóm M4 (thông báo IT5440):

> Kiểm toán các mệnh đề, định lý và chứng minh, làm rõ phạm vi bảo đảm, tính độc lập của nhãn tham chiếu và nguồn gốc
> số liệu thực nghiệm.

Tài liệu gồm bốn phần, tương ứng với bốn nội dung trên. Đối tượng kiểm toán là **phiên bản hiện tại** trên nhánh
`it5440-final`.

| Ký hiệu | Tệp được kiểm |
|---|---|
| E | tiểu luận, `paper/essay/Chapter/3_Methodology.tex` (20 kết quả hình thức và bảng giả thiết A1–A9) |
| P | bài báo, `paper/latex/body.tex` (Theorem 1; dùng chung cho bản nộp và bản arXiv) |
| A | phụ lục chứng minh của bản arXiv, `paper/latex/appendix.tex` |
| I | bản ISSTA đã lưu trữ, `paper/archive/issta2027/`; **không còn cập nhật từ 23/12/2026**, nên A8 và #8 ở bản này là phát biểu cũ |
| C | mã nguồn đã sinh ra mọi số liệu, `code/qlscout/` |

---

## 1. Mệnh đề, định lý và chứng minh

**Cách kiểm.**
- Đọc lại từng bước của mỗi chứng minh và ghi giả thiết mà bước đó thật sự dùng.
- Với mỗi điều kiện được chứng minh dùng tới, dựng phản ví dụ cho trường hợp bỏ điều kiện đó (§1.2).
- Đối chiếu mọi điều chứng minh giả định về thuật toán với hàm tương ứng trong C, vì số liệu được sinh ra từ chính mã
  này.

### 1.1. Bảng kiểm toán

Quy ước cột "Chứng minh": "đầy đủ" là chứng minh từng bước; "phác thảo" là chứng minh chỉ nêu các bước chính, nhưng đủ
để kiểm.

| # | Kết quả (nhãn trong E) | Giả thiết | Chứng minh | Đối chiếu với C | Kết luận |
|---|---|---|---|---|---|
| 1 | Exact union (`prop:union`) | A1(b) | đầy đủ | một truy vấn chung cho mọi atom, gắn nhãn từng kết quả (`evidence.py`) | đúng |
| 2 | Evidence tensor (`cor:tensor`) | A1(b) | hệ quả của #1 | như #1 | đúng |
| 3 | Closure (`prop:closure`) | A1(a) | phác thảo | — | đúng; bổ sung 23/12/2026: H4 đóng hướng lên theo ⪯ giữa các giả thuyết có barrier |
| 4 | Safe pruning (`cor:prune`) | A1(a) | hệ quả của #3 | — | đúng |
| 5 | Trichotomy (`prop:mechanism`) | H2 với b = ∅ | đầy đủ | `exploit.solve` phân loại cặp thành removal và guard | đúng |
| 6 | Single pairs suffice (`prop:pairs`) | A1; ngoại lệ là cặp removal vi phạm S1 | đầy đủ | `exploit.solve` xét mọi cặp khả dụng; trường hợp ngoại lệ được ghi thành residual R_S1 (`analysis.residuals`) | đúng; ngoại lệ là cần thiết (§1.2.1) |
| 7 | Feasible barriers (`lem:barrier`) | dàn hữu hạn | đầy đủ | — | đúng |
| 8 | Exact discriminators (`prop:exact`) | các điều kiện (i)–(iv); (iii): tổng số tập chặn tối tiểu của **mọi** atom barrier trong nhóm cặp vi phạm H3 không quá 12, và mỗi check có không quá 10 phép toán, 3 hằng số | đầy đủ | `exploit.phase_barriers` dùng chung giới hạn 12 cho các atom; `space.barrier_atoms` cắt còn 10 phép toán và 3 hằng số trước khi liệt kê; `exploit.minimal_discriminators` bỏ tập chặn chỉ gồm hằng số cùng mọi tập lớn hơn nó | **phát biểu cũ sai** (giới hạn 12 cho mỗi vị trí, không nêu hai giới hạn cắt), đã sửa 23/12/2026; (ii) và (iv) là cần thiết (§1.2.4) |
| 9 | Convexity (`prop:convex`) | A1 | đầy đủ | lựa chọn tham lam trong `exploit.solve` | đúng |
| 10 | No residual ⇒ solution (`lem:noresidual`) | ngoại lệ là mọi cặp khả dụng đều có sink là phép so sánh | đầy đủ, xét từng loại residual | `analysis.residuals`; luật PF-2 (`PURE_CHECK_OPS`) trong `exploit.solve` | đúng; ngoại lệ là cần thiết (§1.2.2) |
| 11 | Useless expansions (`prop:useless`) | A1(a) | đầy đủ | `analysis.hard_prune` loại nhiều hơn mức mệnh đề cho phép; E gọi quy tắc này là heuristic và đặt giả thiết A9(a) | mệnh đề đúng; quy tắc trong mã là heuristic (§1.2.3) |
| 12 | Anytime improvement (`prop:anytime`) | — | đầy đủ | `search.rollback` (đánh dấu atom chết, hạ mức T, đưa χ về `node`) khớp với định nghĩa tập dead | đúng |
| 13 | Correctness w.r.t. the checker (`prop:llm`) | — | đầy đủ | `exploit.verify` chạy CodeQL thật trên P⁻ và P⁺ và kiểm H2–H5, S1 trước khi `offer`; atom do LLM đề xuất phải khớp với facts | **đúng, với mọi đầu ra của LLM** |
| 14 | Renaming invariance (`prop:rename`) | các điều kiện (i)–(iv) | phác thảo | `experiments/generalize.py` giữ định danh thư viện, literal và tên override, khớp với (i) và (ii) | đúng dưới (i)–(iv) |
| 15 | Termination (`thm:termination`) | có giới hạn I; khi không có giới hạn, cần thêm điều kiện không rollback bước chuyển χ | đầy đủ, dùng hàm thế Ψ | vòng lặp chính và `rollback` trong `search.py` | đúng; điều kiện là cần thiết (§1.2.5) |
| 16 | Relative completeness (`thm:completeness`) | A1 chính xác, A4–A9, C1–C6; A8: không lô mở rộng hay nhóm barrier nào chứa một thành phần của h* bị hết giờ | phác thảo | dựa trên #6, #8, #10, #11, #12, #15; `search.rollback` loại mọi atom của lô | **A8 cũ quá yếu**, đã phát biểu lại 23/12/2026 (§1.2.6); đúng dưới các giả thiết; các giả thiết bị vi phạm xem §2.2 |
| 17 | Iteration bound (`thm:rate`) | A1, A4, A8; bộ sinh ứng viên ε-directed | phác thảo, dùng cận Chernoff | — | đúng |
| 18 | Blind generators (`cor:blind`) | chọn ngẫu nhiên đều k trong N ứng viên | xấp xỉ | — | đúng như một xấp xỉ |
| 19 | Role of the LLM (`cor:llm`) | như #13, #16, #17 | hệ quả | — | đúng |
| 20 | Combination (`prop:combination`) | — | phác thảo | `experiments/baselines.py` (`check`) kiểm H2, H3, S1 cho truy vấn của agent | đúng |

**Mức nhất quán giữa các bản.**
- **P, A:** Theorem 1 (a)–(d) và các chứng minh trong phụ lục dùng đúng các giả thiết của #12–#17.
- **I:** phát biểu (c) chỉ ghi "keeps library bindings and literals". So với E, phát biểu này còn **thiếu** hai điều
  kiện: giữ tên các override, và mô hình của bộ phân tích không phụ thuộc vào tên. Điểm này còn mở vì bản ISSTA đang
  tạm để nguyên.

### 1.2. Vì sao không bỏ được các điều kiện

#### 1.2.1. Single pairs (#6): ngoại lệ S1

S1 đóng theo chiều xuống, nên không suy được từ h_sk sang h_sk[b:=∅] (giả thuyết bỏ barrier).

Phản ví dụ với k_S1 = 20 và h = ({s1, s2}, {k}, T, b, χ):
- **Nguồn s1:**
  - trên P⁻: một đường touching tránh b, và 30 cảnh báo không chạm ΔV mà b cắt;
  - trên P⁺: không có luồng touching.
- **Nguồn s2:**
  - trên P⁻: không có luồng touching;
  - trên P⁺: một luồng touching mà b cắt.

**Kết quả:** h khả thi, nhưng không cặp đơn nào khả thi.

#### 1.2.2. No residual (#10): ngoại lệ PF-2

`exploit.solve` bỏ qua các cặp removal có sink là phép so sánh. Giả sử mọi cặp khả dụng đều thuộc loại này và chưa có
incumbent. Khi đó không residual nào được mở, vòng lặp dừng và trả về từ chối. Giả thiết A9(b) loại trừ trạng thái
này.

#### 1.2.3. Quy tắc bỏ việc nâng T trong mã (#11): heuristic

`analysis.hard_prune` bỏ việc nâng T khi không có residual R2, R2f hoặc RV nào đang mở. Quy tắc này có thể làm mất
nghiệm vì hai lý do:
- H4 đóng theo chiều lên, nên nâng T có thể sửa được một vi phạm H4.
- R2 và R2f chỉ mở khi không có cặp khả dụng nào. Vì vậy hai residual này đóng không có nghĩa là mọi luồng đều chạm ΔV.

**Phản ví dụ:**
- Một cặp removal vi phạm S1, nên chỉ residual R_S1 mở.
- Một cặp khác chỉ chạm ΔV từ mức T1 trở lên và là removal thỏa S1, tức là có một nghiệm ở mức T1.
- Quy tắc loại việc nâng T, nên nghiệm này bị bỏ.

Vì vậy định lý đầy đủ (#16) cần giả thiết A9(a). Ablation "w/o Pruning" tắt đúng quy tắc này và cho kết quả 13 so với
13 CVE trên D-test-J60.

#### 1.2.4. Exact discriminators (#8): điều kiện (ii), (iii) và (iv)

- **(iii):** phát biểu cũ đặt giới hạn 12 cho từng vị trí barrier. Trong mã, giới hạn 12 dùng chung cho mọi atom barrier của
  một nhóm cặp, và danh sách phép toán, hằng số bị cắt còn 10 và 3 trước khi liệt kê. Một barrier cần phép toán thứ 11, hoặc
  tập chặn thứ 13 của nhóm, sẽ không được xét.
- **(ii):** chứng minh dùng tương đương "H5 ⟺ barrier không khớp site cũ nào". Nếu một site cũ trong facts không nằm
  trên luồng touching nào, một barrier khớp site đó vẫn có thể thỏa H5 nhưng bị loại.
- **(iv):** mã bỏ tập chặn chỉ gồm hằng số cùng mọi tập lớn hơn nó, nên các barrier dạng "phép toán + hằng số" không
  được liệt kê.

#### 1.2.5. Termination (#15): rollback bước chuyển χ

Sau một lần timeout, `rollback` đưa χ về `node` nhưng không đánh dấu bước chuyển đó là đã chết, nên frontier đề xuất
lại bước này. Với I = B = ∞, chuỗi "áp dụng → timeout → rollback" có thể lặp mãi. Thực nghiệm dùng I = 8, B = 40 và có
giới hạn thời gian thực, nên mọi lượt chạy đều dừng.

#### 1.2.6. Relative completeness (#16): A8 và rollback theo lô

Phát biểu cũ của A8 là "các lượt chạy cần để đánh giá nghiệm h* kết thúc trong τ". Phát biểu này không đủ:
- `search.rollback` đánh dấu chết **mọi** atom của lô khi lô hết giờ. Một atom của h* có thể mất vì atom khác trong cùng lô chậm.
- `exploit.phase_barriers` đánh giá barrier theo nhóm tối đa bốn cặp; nhóm hết giờ bị đánh dấu costly và không chạy lại.

Vì vậy câu "không bao giờ bị rollback loại bỏ" trong chứng minh không suy ra được từ A8 cũ. A8 mới: không lô mở rộng hay nhóm
barrier nào chứa một thành phần của h* bị hết giờ. Phát biểu này dùng thống nhất ở E, bản arXiv, bài báo và slide 13. Thử lại
từng atom sau rollback sẽ cho phép dùng A8 yếu hơn (Research/BLUEPRINT).

### 1.3. Đọc chéo và việc còn thiếu

Theo phân công (CONTRIBUTIONS, giai đoạn 13), hai người đọc chéo là Nguyễn Quang Huy và Nguyễn Việt Anh. Nguyễn Quang Huy
cũng tham gia viết chứng minh (giai đoạn 6), nên chỉ lượt đọc của Nguyễn Việt Anh là của người không viết chứng minh. Các cột ghi theo
xác nhận của nhóm ngày 24/12/2026; ngày đọc và ý kiến là chung của hai người đọc. Hai điểm sửa ngày 23/12/2026 (A8 của #16, điều
kiện (iii) của #8) được đọc ngày 24/12/2026.

| Kết quả | Lỗi cũ | Phát hiện bởi | Người đọc chéo | Ngày đọc | Ý kiến của người đọc |
|---|---|---|---|---|---|
| #6 | §1.2.1 | Nguyễn Quang Huy, Nguyễn Việt Anh | Nguyễn Quang Huy, Nguyễn Việt Anh | 19/12/2026 | Đồng ý với việc sửa lỗi |
| #10 | §1.2.2 | Nguyễn Quang Huy, Nguyễn Việt Anh | Nguyễn Quang Huy, Nguyễn Việt Anh | 19/12/2026 | Đồng ý với việc sửa lỗi |
| #12 | xem bảng §1.1 | Nguyễn Quang Huy, Nguyễn Việt Anh | Nguyễn Quang Huy, Nguyễn Việt Anh | 19/12/2026 | Đồng ý với việc sửa lỗi |
| #15 | §1.2.5 | Nguyễn Quang Huy, Nguyễn Việt Anh | Nguyễn Quang Huy, Nguyễn Việt Anh | 19/12/2026 | Đồng ý với việc sửa lỗi |
| #16 | §1.2.3 và §1.2.6 (A8 sửa 23/12/2026) | Nguyễn Quang Huy, Nguyễn Việt Anh (§1.2.3); giảng viên (A8, góp ý 23/12/2026) | Nguyễn Quang Huy, Nguyễn Việt Anh | 19/12/2026 (§1.2.3); 24/12/2026 (A8) | Đồng ý với việc sửa lỗi |
| #8 | §1.2.4 (điều kiện (iii) sửa 23/12/2026) | Nguyễn Quang Huy, Nguyễn Việt Anh (điều kiện (ii), (iv)); giảng viên (điều kiện (iii), góp ý 23/12/2026) | Nguyễn Quang Huy, Nguyễn Việt Anh | 19/12/2026 (điều kiện (ii), (iv)); 24/12/2026 (điều kiện (iii)) | Đồng ý với việc sửa lỗi |

---

## 2. Phạm vi bảo đảm

### 2.1. Những gì được bảo đảm

| Bảo đảm | Điều kiện | Loại |
|---|---|---|
| Mọi truy vấn được chấp nhận đã chạy thật trên P⁻ và P⁺ và thỏa H1–H5, S1, với mọi đầu ra của LLM (#13) | không; H4, H5 chỉ có nội dung khi truy vấn có barrier (16/52 trên D-QLC), với 36 truy vấn còn lại chúng đúng hiển nhiên | chứng minh, khớp với mã |
| Incumbent chỉ tốt lên; dừng ở bất kỳ lúc nào cũng trả về nghiệm đã kiểm tốt nhất (#12) | không | chứng minh, khớp với mã |
| Dừng trong các giới hạn I, B và thời gian (#15) | không | chứng minh, khớp với mã |
| Dừng khi không đặt giới hạn (#15) | không rollback bước chuyển χ | có điều kiện |
| Truy vấn mang nhãn H6 bất biến khi đổi tên định danh (#14) | phép đổi tên giữ định danh thư viện, literal và tên override; mô hình của bộ phân tích không phụ thuộc vào tên; không có reflection qua literal | có điều kiện |
| Đầy đủ tương đối (#16) | A1 chính xác, A4–A9, C1–C6 | có điều kiện; với CodeQL chỉ đúng trên tensor |
| Số vòng lặp không phụ thuộc vào kích thước không gian (#17) | A1, A4, A8; bộ sinh ứng viên ε-directed | có điều kiện |
| Câu trả lời ở tầng hai của QLScout+Agent thỏa H2, H3, S1 trên lượt chạy thật (#20) | không | chứng minh, khớp với mã |

### 2.2. Trạng thái các giả thiết

| Giả thiết | Trong thực tế |
|---|---|
| A1 (đơn điệu, độc lập theo cặp) | chính xác với reachability, chỉ xấp xỉ với CodeQL. Mã có ghi `E1_jaccard_old`, nhưng các tệp kết quả đã công bố không chứa trường này, nên **độ lệch chưa được định lượng** |
| A2 (luồng đi qua ΔV) | sai với các bản vá chỉ sửa cấu hình; khi đó kết quả là từ chối |
| A4 (khai thác chính xác) | đã chứng minh, trừ ngoại lệ của #6 và các trường hợp ngoài điều kiện của #8 |
| A6 (ngôn ngữ chứa nghiệm) | sai với luồng ngầm (implicit flow) |
| A7 (frontier chứa thành phần còn thiếu) | **bị vi phạm**: 3 CVE chỉ giải được khi có LLM |
| A8 (không lô hay nhóm barrier nào chứa một thành phần của nghiệm bị hết giờ) | **bị vi phạm**: 5 CVE không giải được khi có LLM vì hết giờ |
| A9 (hai lựa chọn cài đặt) | chưa đo; ablation "w/o Pruning" không làm mất CVE nào |

### 2.3. Những gì không được bảo đảm

- **Đúng so với nhãn tham chiếu.** Mọi bảo đảm chỉ là đối với bộ kiểm H1–H5, S1. Một truy vấn qua bộ kiểm vẫn có thể báo
  một phương thức mà benchmark không coi là có lỗi: 7 trên 52 truy vấn Java được chấp nhận trên D-QLC.
- **Bản vá là nguyên nhân của sự im lặng, khi truy vấn không có barrier.** 29/36 truy vấn loại này đúng, so với 16/16 truy vấn có
  barrier; ở 5/7 false accept, phương thức bị báo đã bị xóa hoặc chuyển chỗ trên P⁺ ([GROUND_TRUTH.md](GROUND_TRUTH.md) §3).
- **"Chạm ΔV" theo đúng vị trí.** Mã so ΔV theo tên callable, và mọi lớp ẩn danh trùng tên nhau. Ở CVE-2021-30181, H2 thỏa nhờ
  trùng tên với một lớp ẩn danh không liên quan. Các chứng minh đúng với ΔV như mã định nghĩa, không phải với "code bị sửa".
- **Tính đủ về ngữ nghĩa.** Barrier mô tả hành vi của một check; phương pháp không chứng minh check đó chặn được mọi
  payload.
- **Tính đầy đủ trong cài đặt thật.** A1 chỉ xấp xỉ, frontier chỉ có bán kính một bước, A7 và A8 bị vi phạm (§2.2), A9
  chưa đo.
- **Tối ưu toàn cục.** Truy vấn trả về là tốt nhất theo f trong số các nghiệm khai thác đã đề xuất, không phải trên toàn
  bộ F^real.
- **Truy vấn do agent viết.** Các truy vấn này không được xây từ ngôn ngữ giả thuyết, có thể dùng tên nội bộ và không
  được kiểm H4, H5.

### 2.4. Phạm vi của các khẳng định thực nghiệm

- Thí nghiệm "constraints as a checker" (false accepts của agent giảm từ 12 xuống 3, p_H = 0,035) chỉ đo tác dụng của
  **H2, H3, S1**.
- Bằng chứng về H4 và H5 chỉ đến từ ablation: bỏ H4 cho 12 so với 13 CVE, bỏ H5 cho 14 so với 13 CVE; cả hai khác biệt
  đều không có ý nghĩa thống kê.
- Abstract, phần đóng góp và RQ1 trong E và P đều phát biểu đúng phạm vi này.

---

## 3. Tính độc lập của nhãn tham chiếu

**Tiêu chí Success:** trên P⁻, truy vấn báo ít nhất một đường đi **đi qua** một phương thức có lỗi theo nhãn; trên P⁺, không
đường nào như vậy (`score_sarif` xét mọi vị trí trên đường đi, giống QLCoder).

Ràng buộc H2 và H3 đòi đường đi chạm vùng thay đổi ΔV, tức các callable bị bản vá sửa (không tính test). Nếu nhãn cũng
được suy ra từ bản vá, một phần độ chính xác của các truy vấn được chấp nhận là do cách xây dựng chứ không do phương pháp.

### 3.1. Java (D-test-J, D-QLC)

- **Nguồn:** `data/fix_info.csv` của CWE-Bench-Java, phân phối kèm QLCoder (commit `b879ac2`). Mỗi dòng là một phương
  thức, gồm tệp, lớp, tên phương thức, khoảng dòng và commit.
- **Cách tạo:** 972 trên 989 dòng của D-QLC (98,3 %) có commit nằm trong tập commit sửa lỗi của CVE
  (`project_info.csv`). Như vậy nhãn Java là các phương thức bị bản vá sửa, đã được benchmark chọn lọc, và **không độc
  lập với bản vá**.
- **Nhãn không trùng hoàn toàn với ΔV:**
  - Việc chấm điểm dùng truy vấn vị trí của QLCoder, không dùng ΔV.
  - QLScout có 7 false accept trên D-QLC, đều không có barrier: 6 ca không có đường P⁻ nào đi qua phương thức có nhãn, 1 ca
    còn đường P⁺ đi qua nhãn. Đã mở SARIF ([GROUND_TRUTH.md](GROUND_TRUTH.md) §3).
- **Mức chồng lấp với ΔV (đã đo, 161/161 CVE; chi tiết ở [GROUND_TRUTH.md](GROUND_TRUTH.md)):**
  - 634/980 nhãn (64,7 %) nằm trong ΔV; tính riêng nhãn không phải test là 634/816 (77,7 %).
  - 164 nhãn là phương thức test, nằm ngoài ΔV theo định nghĩa; 142 nhãn thuộc tệp trong ΔV nhưng là phương thức không
    bị sửa.
  - 319/427 tệp trong ΔV (74,7 %) có chứa phương thức có nhãn.
  - Kết luận: nhãn Java phụ thuộc mạnh vào bản vá nhưng không trùng ΔV.
- **Bài báo đã nêu:** mục đe dọa tính hợp lệ của P ghi "the Java ground truth also lists changed methods, which favours
  checkers based on the changed region".

### 3.2. Python (D-test-P)

- **Nguồn:** `code/qlscout/experiments/data/gt_python.csv`, gồm 227 dòng cho 50 CVE. **Cả 227 dòng** đều có
  `reviewer = ast-rule`: nhãn được sinh bằng luật AST từ các hàm không phải test bị bản vá sửa, không có người gán nhãn.
- **Hệ quả:** theo định nghĩa, nhãn Python gần như trùng với ΔV. Một truy vấn qua H2, H3 gần như chắc chắn được tính là
  Success, nên kết quả Python **không phải bằng chứng độc lập**.
- **Bài báo và tiểu luận đã nêu:**
  - P ghi "we do not count Python as evidence".
  - E ghi kết quả Python là "partly by construction".
  - Các kiểm định chính (McNemar với hiệu chỉnh Holm) chỉ dùng dữ liệu Java.

### 3.3. Việc chưa làm

| Việc | Phương án |
|---|---|
| Gán nhãn Python độc lập | 2 người gán nhãn độc lập, không xem ΔV và đầu ra của QLScout; đo Cohen's kappa; phân xử các trường hợp bất đồng |
| Đánh giá Java trên nhãn không lấy từ bản vá | chọn các CVE có PoC hoặc báo cáo khai thác để xác định phương thức có lỗi mà không dựa vào diff |

---

## 4. Nguồn gốc số liệu thực nghiệm

### 4.1. Các tệp kết quả

Tất cả nằm trong `code/qlscout/experiments/results/`. Đây là ảnh chụp cuối ngày 03/12/2026, sau khi đã thu toàn bộ job
Kaggle.

| Tệp | Sinh bởi | Nội dung |
|---|---|---|
| `kaggle_units.json` | thu từ các job Kaggle | 6.811 đơn vị; mỗi đơn vị gồm job, phiên bản mã, run, CVE, trạng thái, Success, thời gian |
| `report_results.json` | `python -m qlscout.experiments.report` | các bảng chính của Chương 4 trong E và của P |
| `report_extras.json` | `python -m qlscout.experiments.report_extras` | QLScout+Agent, ablation ràng buộc, vai trò của LLM, ngân sách |
| `g3_units.json` | thu từ các job Kaggle `w2-*` và `w9-*` | các đơn vị của thí nghiệm khái quát hóa X2a, X2b, X2c |
| `g3_final.json` | `python -m qlscout.experiments.g3_report` | bảng khái quát hóa (đổi tên định danh, H6) |
| `stats.json` | `python -m qlscout.experiments.stats_report` | mọi kiểm định thống kê và khoảng tin cậy |
| `phase0_report.json` | script điều phối Kaggle (không phân phối) | kiểm tra trước khi chạy |

SHA-256 của các tệp:

```
kaggle_units.json    d4c4b8d92fea64260076ed02e977dcea04d439d0d069f9767051a21815a809eb
report_results.json  8d83c6b7ac50b0e3bcc42553008882bed5c6149805a39a3517f7f61bf73ba854
report_extras.json   9df8d5e42336375ed4498c0cad39ea65edc247d46e2ab5b566d10a3f6045aee6
g3_units.json        8393a3b7b647c5149e6a932956b704687296d95a625dabf583cd8e17d5bac185
g3_final.json        091047f4124c130f1a4b020e4176781fc785438bb23c6d6ac0315c851fd783b8
stats.json           9bfbc54ae3e1d9f51c74928ad8c9bb131e8430ee80f2abda29716289f89beb6b
phase0_report.json   fa27a3a3511f19ff3b72f67fb7af36d207b990862a2eb433e45355eefaecd975
```

Số liệu so sánh của QLCoder, IRIS và CodeQL là **số đã công bố** theo từng CVE (QLCoder commit `b879ac2`); nhóm không
chạy lại các công cụ này.

### 4.2. Mức tái lập

| Mức | Từ đâu | Tái lập được gì |
|---|---|---|
| 1 | các tệp JSON đã phân phối | `stats_report` tính lại mọi kiểm định, kết quả trùng từng byte với `stats.json` |
| 2 | các thư mục chạy (khoảng 44 GB kèm database, không phân phối) | `report_results.json`, `report_extras.json`, `g3_final.json` |
| 3 | chạy lại toàn bộ trên Kaggle hoặc máy Mac | mọi số liệu, với sai khác nằm trong mức dao động do LLM không tất định |

### 4.3. Trạng thái

| Việc | Trạng thái |
|---|---|
| Nguồn gốc từng tệp, cấu hình từng run, ánh xạ số liệu → khóa JSON | xong: [PROVENANCE.md](PROVENANCE.md) |
| `Evidence/check_numbers.py`: so bảng tab:rq1 (P, E, slide), các bảng ablation, chi phí, cảnh báo, so sánh chọn lọc của P và các khẳng định chính với các tệp JSON | xong: 122/122 khớp |
| Trường `code_version` trong `kaggle_units.json` | là mã băm do script điều phối ghi, không phải commit git; 3.107/6.811 đơn vị để trống |
| Số lượt gọi LLM và chi phí API | chờ tệp usage của nhóm |
| Độ lệch giữa tensor và lượt chạy thật (giả thiết A1) | chỉ đo được nếu còn giữ các thư mục chạy |
