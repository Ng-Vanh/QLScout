# Kiểm toán mệnh đề, định lý và chứng minh của QLScout

Yêu cầu riêng của nhóm M4 trong thông báo IT5440 (§3): *kiểm toán các mệnh đề, định lý và chứng minh, làm rõ phạm vi
bảo đảm*. Tài liệu này gồm hai phần:

- **Phần I — Kiểm toán bản trước khi sửa** (commit `983fa26`, nhánh `it5440-final`, ngày 17/12/2026): mỗi kết quả hình
  thức được đọc lại từng bước, đối chiếu giữa các bản tài liệu và với mã nguồn đã sinh ra số liệu.
- **Phần II — Sửa đổi và kiểm toán lại**: nội dung đã sửa ở từng bản và kết quả đọc lại sau khi sửa.

Các bản được kiểm toán:

| Ký hiệu | Tệp | Nội dung hình thức |
|---|---|---|
| E | `paper/essay/Chapter/3_Methodology.tex` (tiểu luận, Chương 3) | 20 kết quả, chứng minh dạng rút gọn |
| P | `paper/latex/body.tex` (bản nộp `paper.tex` và bản arXiv `arxiv.tex` dùng chung) | 5 kết quả và Theorem `thm:main` (a)–(d) |
| A | `paper/latex/appendix.tex` (phụ lục bản arXiv) | chứng minh các kết quả của P |
| I | `paper/latex/issta/body.tex`, `issta/appendix.tex` (bản ISSTA 2027) | giống P và A |
| C | mã nguồn `code/qlscout/` (phiên bản đã chạy thực nghiệm) | đối chiếu giả thiết với cài đặt |

Cách làm: đọc từng chứng minh; với mỗi bước, ghi giả thiết thật sự được dùng; tìm phản ví dụ khi một bước không suy ra
được; đối chiếu phát biểu giữa E, P, A, I; đối chiếu điều mà chứng minh giả định về thuật toán với hàm tương ứng trong
mã nguồn. Mã nguồn **không** được sửa: mọi số liệu trong bài đến từ phiên bản này, nên lý thuyết được sửa để khớp với
cài đặt, không làm ngược lại.

Loại bảo đảm dùng trong bảng:
**(a)** chứng minh cho thủ tục đã cài đặt · **(b)** chứng minh trên mô hình tensor (đúng khi A1 đúng) ·
**(c)** phụ thuộc giả thiết chưa kiểm chứng · **(d)** kiểm chứng bằng thực nghiệm.

---

# Phần I. Kiểm toán bản trước khi sửa

## I.1. Tổng hợp

| # | Kết quả (nhãn trong E) | Giả thiết dùng | Loại | Kết luận kiểm toán | Mức |
|---|---|---|---|---|---|
| 1 | Exact union (`prop:union`) | A1(b) | (b) | Đúng | — |
| 2 | Evidence tensor (`cor:tensor`) | A1(b) | (b) | Đúng | — |
| 3 | Closure of the constraints (`prop:closure`) | A1(a) | (b) | Đúng. A chỉ phát biểu A1(b) nhưng chứng minh dùng A1(a) | thấp |
| 4 | Safe pruning (`cor:prune`) | A1(a) | (b) | Đúng | — |
| 5 | Trichotomy (`prop:mechanism`) | — | (a) | Phát biểu (U) chồng lên (R): "exactly one" chỉ đúng khi (U) được định nghĩa là phần bù | thấp |
| 6 | Single pairs suffice (`prop:pairs`) | A1 | (b) | **Sai**: chứng minh bỏ quên S1; có phản ví dụ (I.2.2) | **cao** |
| 7 | Structure of feasible barriers (`lem:barrier`) | closure | (b) | Đúng (E không có chứng minh; A có) | thấp |
| 8 | Exact minimal discriminators (`prop:exact`) | A1 + 2 điều kiện | (b) | **Thiếu giả thiết** (site cũ phải cắt luồng touching) và **mã lệch lý thuyết** (tập chặn chỉ gồm hằng số) | **trung bình** |
| 9 | Convexity and greedy extremality (`prop:convex`) | A1 | (b) | Đúng nhưng phát biểu yếu hơn điều được dùng (bỏ H4, H5) | thấp |
| 10 | No residual implies a solution (`lem:noresidual`) | cài đặt | (a) | **Sai với cài đặt**: có trường hợp R = ∅ mà chưa có incumbent (I.2.3) | **cao** |
| 11 | Useless expansions (`prop:useless`) | A1(a) | (b) | **Sai**: (a), (b) bỏ quên H2 của các cặp khác, H4, H5; có phản ví dụ (I.2.1). Mã dùng (a) để loại bỏ ứng viên | **cao** |
| 12 | Anytime monotone improvement (`prop:anytime`) | C4 | (a) | Bao hàm thức sai khi rollback hạ mức T hoặc trả χ về `node`; chứng minh mô tả rollback khác mã | trung bình |
| 13 | Correctness w.r.t. the checker (`prop:llm`) | cài đặt | (a) | **Đúng**, đã đối chiếu mã (`exploit.verify` chạy thật H2–H5, S1) | — |
| 14 | Invariance under renaming (`prop:rename`) | cô lập tên | (c) | **Thiếu giả thiết** (override thư viện, heuristic theo tên, reflection). P và I thiếu cả điều kiện về định danh thư viện và literal mà E có | trung bình |
| 15 | Termination (`thm:termination`) | C1 | (a) | **Chứng minh sai với cài đặt**: rollback bước χ có thể lặp vô hạn khi I = B = ∞; hàm thế không tính đúng rollback mức T | **cao** |
| 16 | Relative completeness (`thm:completeness`) | A1, A4–A8, C1–C6 | (c) | **Chứng minh dựa vào #6, #10, #11 đều sai**; P/A/I viết "approximate monotonicity" trong khi chứng minh cần A1 chính xác | **cao** |
| 17 | Iterations independent of the space (`thm:rate`) | A1, A4, A8, ε-directed | (c) | Đúng (đã kiểm lại cận Chernoff) | — |
| 18 | Blind generators (`cor:blind`) | — | xấp xỉ | Đúng như một xấp xỉ (E đã ghi ≈) | — |
| 19 | Role of the LLM (`cor:llm`) | #13, #16, #17 | (c) | Kế thừa các lỗi của #16; dữ liệu đã cho thấy A7, A8 bị vi phạm (E §3.8.3 đã nêu) | trung bình |
| 20 | Properties of the combination (`prop:combination`) | quy tắc quyết định | (a) | **(c) sai với mã**: checker của agent chỉ kiểm H2, H3, S1, không kiểm H4, H5 | **cao** |
| — | Bảng giả thiết, A1 | — | — | Ghi "deviation measured" nhưng không có số đo nào trong bài hay trong `results/` | trung bình |
| — | Mô tả baseline LLM-Agent+Check (E Ch.4, P, I, slide) | — | — | **Sai sự thật**: ghi "H2–H5, S1", mã chỉ kiểm H2, H3, S1 → hệ quả cho khẳng định RQ1 (I.2.8) | **cao** |

Tóm lại: 7 kết quả đúng nguyên văn (#1, 2, 4, 13, 17, 18 và #3 về nội dung). 5 kết quả sai hoặc sai với cài đặt (#6,
10, 11, 15, 20) và kéo theo #16 và #19. Có 4 chỗ thiếu giả thiết hoặc diễn đạt lỏng (#5, 8, 9, 14) và 2 lỗi mô tả
ngoài phần định lý. **Kết quả trung tâm #13 (đúng đối với bộ kiểm, với mọi đầu ra của LLM) đứng vững**, và không con số
thực nghiệm nào phụ thuộc vào các kết quả bị sai: mọi truy vấn được chấp nhận đều đã được chạy lại thật trên hai phiên
bản. Phạm vi bị thu hẹp là phạm vi của các bảo đảm lý thuyết về tính đầy đủ và sự dừng.

## I.2. Chi tiết các phát hiện

### I.2.1. `prop:useless` (Useless expansions) — sai

**Phát biểu (E, P, I):** với 𝒜 và χ cố định, (a) nâng T chỉ có thể tạo giả thuyết khả thi mới khi R2 ∪ R2f ∪ RV ≠ ∅;
(b) chuyển χ từ `node` sang `arg` chỉ có thể tạo giả thuyết khả thi mới khi R2 ≠ ∅; (c) bỏ phép toán khỏi một barrier
vi phạm H5 không bao giờ làm nó thỏa H5.

**Lỗi trong chứng minh (a):**
1. Chứng minh chỉ xét giả thuyết vi phạm H3 hoặc S1 (đúng: các vi phạm này giữ nguyên khi đi lên theo ⪯) và giả thuyết
   vi phạm H2. Nó **bỏ quên H4 và H5**. H4 đóng lên theo ⪯ nên có thể được sửa khi nâng T; H5 không đóng theo T, nên
   có thể chuyển từ sai sang đúng.
2. Câu "khi R2 và R2f đóng thì mọi luồng đều đã chạm ΔV" sai: theo bảng residual (và theo `analysis.residuals`), R2 và
   R2f chỉ được mở khi **không có cặp khả dụng nào**. Khi đã có một cặp khả dụng, các cặp khác vẫn có thể vi phạm H2
   mà R2 vẫn đóng.
3. Khi đã có incumbent, residual duy nhất là Rq, nên R2, R2f, RV đều đóng, trong khi nâng T vẫn có thể tạo giả thuyết
   khả thi mới có f lớn hơn.

**Phản ví dụ 1 (H2 của cặp khác).** Cặp p1 khả dụng ở T0, thuộc loại removal nhưng vi phạm S1 (residual RS1). Cặp p2
không chạm ΔV ở T0 nhưng chạm ở T1 (đi qua phép đọc trường ở sink), loại removal và thỏa S1. Ở T0 chỉ có RS1 mở, nên
(a) cấm nâng T, trong khi ở T1 giả thuyết p2 là khả thi.

**Phản ví dụ 2 (H5).** Cặp (s,k) loại guard. Trên Pm, ở T0 luồng touching duy nhất từ u đến v đi qua check cũ mà barrier
b khớp, nên H5 (hoặc H2) sai. Ở T1 có thêm đường u → v chạm ΔV và tránh check đó; đường này chỉ có trên Pm vì bản vá đã
bỏ phép đọc trường. Trên Pp, luồng ở T0 bị b cắt và ở T1 không có đường mới. Khi đó ở T1: H2, H3, H4, H5 đều đúng. Ở
T0 chỉ R3/R5 mở, nên (a) cấm nâng T.

**(b)** sai vì cùng lý do: H4 đóng lên theo χ (Touch_arg ⊇ Touch_node), H5 có thể đổi chiều. Phần (c) đúng (là
`cor:prune`).

**Đối chiếu mã:** `analysis.hard_prune` loại mọi ứng viên nâng T khi không có R2, R2f, RV mở (bật mặc định,
`use_hard_prune = true`; tắt = ablation E7). Phần (b) không được dùng để loại bỏ: mã chỉ bỏ ứng viên χ khi χ đã là
`arg`. Frontier chỉ đề xuất nâng T khi R2f hoặc RV mở, nên quy tắc này chỉ loại các bước nâng T do luật hoặc LLM đề xuất.

**Hệ quả:** quy tắc loại bỏ nâng T là một heuristic, không phải hệ quả của một mệnh đề. Chứng minh `thm:completeness`
("hard pruning chỉ dùng Prop. useless, vốn chỉ bỏ các bước không thể tạo giả thuyết khả thi") không đứng vững.

### I.2.2. `prop:pairs` (Single pairs suffice) — sai

**Lỗi:** ở nhánh "H4 sai với h_sk", chứng minh kết luận h_sk[b:=∅] khả thi vì "H4, H5 đúng hiển nhiên". Nhưng
h_sk[b:=∅] ⪰ h_sk, còn S1 đóng **xuống**, nên S1 của h_sk không suy ra S1 của h_sk[b:=∅]. Khi bỏ barrier, số cảnh báo
(kể cả không chạm ΔV) trên Pm có thể vượt k_S1.

**Phản ví dụ.** k_S1 = 20, h = ({s1, s2}, {k}, T, b, χ).
- s1: trên Pm có một đường touching π tránh b, cộng thêm 30 cảnh báo không chạm ΔV, đều đi qua các check mà b khớp
  (bị b cắt). Trên Pp không có luồng touching nào.
- s2: trên Pm không có luồng touching; trên Pp có một luồng touching và b cắt nó.

Khi đó h thỏa H2 (π), H3, H4 (nhờ s2), H5, S1 (1 cảnh báo), nên h khả thi. Nhưng (s1,k) có b vi phạm H4; (s1,k) không có
b vi phạm S1 (31 > 20); (s2,k) vi phạm H2. Không cặp đơn nào khả thi.

**Đối chiếu mã:** `exploit.solve` chỉ xây nghiệm từ cặp đơn rồi mở rộng (`generalize`). Cặp (s1,k) là removal và vi phạm
S1, nên mã mở residual RS1 cho nó: trường hợp này **được ghi lại**, nhưng không được giải.

**Hệ quả:** A4 cho S, K ("đã chứng minh" trong bảng giả thiết) chỉ đúng khi trường hợp trên không xảy ra.

### I.2.3. `lem:noresidual` (No residual implies a solution) — sai với cài đặt

E và A không có chứng minh. Tôi lập chứng minh theo các trường hợp từ `analysis.residuals` và `exploit.solve`:
không có incumbent và không có cặp khả dụng thì có R2; một cặp guard không có nghiệm thì có R3; một cặp removal chỉ có
thể vi phạm S1 (H2 đúng vì khả dụng, H3 đúng vì removal, H4, H5 rỗng nghĩa) và khi đó có RS1; có nghiệm mà không nghiệm
nào qua verify thì có RV.

**Ngoại lệ:** `exploit.solve` bỏ qua mọi cặp removal có sink là một phép so sánh (`PURE_CHECK_OPS`, luật PF-2: một lời
gọi `startsWith` bị xóa không phải là lỗ hổng). Nếu **mọi** cặp khả dụng đều là removal với sink như vậy và thỏa S1, thì
không có nghiệm, không có R3, R5, RS1, RV. Khi đó R = ∅ trong khi inc = ⊥, và vòng lặp dừng (`if not R: break`) rồi
trả về từ chối, kể cả khi một nghiệm khác tồn tại ngoài vùng hiện tại.

**Hệ quả:** nhánh "R = ∅" trong chứng minh `thm:completeness` không đứng vững.

### I.2.4. `thm:termination` (Termination) — chứng minh sai với cài đặt

1. **Rollback bước χ.** `search.rollback` trả χ về `node` khi lượt đánh giá sau khi chuyển sang `arg` bị timeout, nhưng
   không đánh dấu bước này là đã chết. Frontier đề xuất lại χ := `arg` mỗi khi R2 mở và χ = `node` (`analysis.frontier`);
   `hard_prune` chỉ bỏ nó khi χ đã là `arg`. Nếu lượt đánh giá luôn timeout, chu trình áp dụng → timeout → rollback lặp
   lại. Với I = B = ∞ (và không có giới hạn thời gian thực), RGX không dừng. Hàm thế Ψ tăng lại 1 ở mỗi rollback, nên
   lập luận "mỗi vòng áp dụng giảm Ψ" không đủ.
2. **Rollback bước T.** `cap_T` hạ cả T và mức trần. Hạng tử |𝓛| − idx(T_t) của Ψ **tăng** khi T bị hạ; phải tính cả mức
   trần vào Ψ.
3. **Atom bị rollback** được giữ trong không gian với cờ `_dead` (không bị xóa), nên |𝒰 \ 𝒜_t| không tăng. Chứng minh
   và E mô tả "rollback removes atoms", không khớp mã nhưng không làm sai kết luận.
4. Tính hữu hạn của 𝒰(Φ_{ℓmax}) cần số dạng (form) là hữu hạn; điều này đúng vì tệp đăng ký dạng là hữu hạn nhưng chưa
   được nêu.

Trong thực nghiệm, RGX luôn dừng vì I = 8, ngân sách 40 lượt và giới hạn thời gian 115 phút; chỉ phát biểu "kể cả với
I = ∞ và B = ∞" là sai.

### I.2.5. `thm:completeness` và `thm:main`(d) — chứng minh không đứng vững

- Dựa vào I.2.1 (loại bỏ "đã chứng minh"), I.2.2 (A4 cho S, K) và I.2.3 (nhánh R = ∅).
- P, A, I viết "under **approximate** monotonicity of the solver … verification succeeds by approximate monotonicity".
  Đây là lỗi logic: tính đơn điệu xấp xỉ không bảo đảm lượt chạy thật thành công. Chứng minh trong E dùng A1 **chính xác**.
- P, A, I viết "RGX accepts whenever the language contains a solution", bỏ các giả thiết A4, A5, A6 và điều kiện C1–C6
  mà E nêu.

### I.2.6. `prop:exact` (Exact minimal discriminators) — thiếu giả thiết, mã lệch

1. **Giả thiết ẩn.** Chứng minh (A, Claim 2) dùng "H5 đúng với O ⟺ barrier không khớp site cũ nào". Chiều ⟸ đúng. Chiều
   ⟹ cần thêm: mỗi site cũ cùng mode trong facts, khi bị khớp, **cắt một luồng touching** của cặp. Nếu một site cũ không
   nằm trên luồng touching nào, barrier khớp nó vẫn thỏa H5. Khi đó U5 lớn hơn bao đóng lên của các tập chặn, và một
   barrier khả thi có thể không chứa tập chặn tối thiểu nào thỏa H3.
2. **Mã lệch.** `exploit.minimal_discriminators` ghi nhận một tập chặn tối thiểu **chỉ gồm hằng số** vào `found` rồi mới
   bỏ nó (một check cần ít nhất một phép toán). Vì mọi tập lớn hơn một phần tử của `found` đều bị bỏ qua, các barrier
   "phép toán + hằng số đó" không bao giờ được liệt kê. Ví dụ: hai site cũ có items {a, b}, site mới có items
   {a, b, "y"}; họ tập = {{"y"}}; tập chặn tối thiểu duy nhất là {"y"} (bị bỏ); {a, "y"} và {b, "y"} không được thử.
   Các thủ tục descend và relax có thể bù lại một phần, nhưng chiều "nếu" của mệnh đề không đúng cho cài đặt.

### I.2.7. `prop:combination` (c) — sai với mã

Mệnh đề nói mọi câu trả lời của tầng hai thỏa H2–H5 và S1. Mã (`experiments/baselines.py`, `check`) chỉ kiểm **H2, H3,
S1**; H4, H5 không được định nghĩa cho một truy vấn không có barrier tách riêng. Chính E (đoạn sau mệnh đề) cũng viết
"its silence on P+ is not explained by a barrier verified by H4 and H5", mâu thuẫn với (c).

### I.2.8. Mô tả baseline LLM-Agent+Check — sai sự thật, ảnh hưởng khẳng định RQ1

LLM-Agent+Check và tầng hai của QLScout+Agent dùng cùng checker ở I.2.7. Các chỗ ghi "H2–H5, S1":

| Tệp | Dòng |
|---|---|
| `paper/latex/body.tex` | 242, 246, 265, 283, 323, 524 (cột "Checked" của bảng so sánh, dòng QLScout: đúng, giữ) |
| `paper/latex/issta/body.tex` | 240, 244, 263, 283, 323 |
| `paper/latex/appendix.tex` | 48, 75 |
| `paper/essay/Chapter/3_Methodology.tex` | 834, 856 |
| `paper/essay/Chapter/4_Experiment_evaluation.tex` | 91, 249 |
| `paper/essay/Chapter/5_Solution_contribution.tex` | 50 |
| `slides/source/build_slides.py` | 820, 833 |

**Hệ quả cho khẳng định:** thí nghiệm "the constraints as a checker" (12 → 3 false accepts, p_H = 0,035) đo tác dụng của
**H2, H3, S1** (tiêu chí hai phiên bản giới hạn ở ΔV, cộng giới hạn số cảnh báo), không đo H4, H5. Bằng chứng cho H4, H5
là các ablation C1, C2 của RQ4. Mọi câu nói checker thí nghiệm này "là các ràng buộc chấp nhận của QLScout" hoặc chứng
tỏ tác dụng của H4, H5 phải sửa.

### I.2.9. Các điểm thấp hơn

- **`prop:closure` trong A:** A chỉ phát biểu A1 như "đường đi không phụ thuộc atom chọn đầu mút" (A1(b)), nhưng chứng
  minh dùng tính đơn điệu theo T và barrier (A1(a)).
- **`prop:mechanism`:** khi (R) đúng thì "không barrier nào của vùng hoạt động" cũng đúng, nên (R) và (U) cùng đúng theo
  câu chữ. A định nghĩa (U) là phần bù của (G) khi (R) sai, đúng ý nhưng phải đưa vào phát biểu. (G) phải nói "barrier
  của vùng".
- **`prop:convex`:** phát biểu chỉ nói về H2 ∧ H3 ∧ S1, trong khi `generalize` (mã) giữ cả H4, H5. Kiểm lại: với (T, b, χ)
  cố định, H4 đóng lên theo (S,K); H5 đóng xuống theo (S,K) nhờ A1(b) (H5 đúng với (S,K) khi và chỉ khi đúng với từng
  cặp). Vậy tập khả thi đầy đủ vẫn lồi và kết luận về generalize vẫn đúng: có thể phát biểu mạnh hơn.
- **`prop:anytime`:** bao hàm thức H(𝒜_t, Θ_t) \ dead ⊆ H(𝒜_{t+1}, Θ_{t+1}) sai khi rollback hạ mức trần T hoặc trả χ
  về `node` (Θ thu hẹp); phải tính các mức và quan hệ bị rút lại vào "dead". Phần "rollback không chạm incumbent" đúng
  với mã: `exploit.run` chỉ cập nhật incumbent ở bước cuối, sau mọi truy vấn của vòng.
- **`prop:rename`:** cần thêm (i) ρ giữ tên các khai báo override hoặc cài đặt khai báo của thư viện; (ii) mô hình thư
  viện và các bước mặc định của bộ phân tích không phụ thuộc tên khai báo của repository; (iii) không có reflection phân
  giải tên của repository từ literal. Thí nghiệm đổi tên (`experiments/generalize.py`) đã giữ tên override, phù hợp với
  (i). P và I thiếu cả điều kiện "không chạm định danh thư viện và literal" mà E có.
- **A1 "deviation measured":** mã có chỉ số `E1_jaccard_old` (Jaccard giữa cảnh báo dự đoán bởi tensor và cảnh báo của
  lượt chạy thật), nhưng không tệp nào trong `results/` chứa nó và bài không báo cáo số đo này.

## I.3. Đối chiếu giữa các bản

| Nội dung | E | P | A | I |
|---|---|---|---|---|
| A1 | (a) và (b) | không nêu | chỉ (b) | chỉ (b) |
| Completeness | A1 chính xác, A4–A8, C1–C6 | "approximate monotonicity", thiếu A4–A6 | "approximate monotonicity" | như P, A |
| Renaming | có điều kiện thư viện và literal | thiếu | thiếu | thiếu |
| Single pairs | mệnh đề riêng | một câu trong văn bản | chứng minh | như A |
| Checker của agent | H2–H5 | H2–H5 | H2–H5 | H2–H5 |

---

# Phần II. Sửa đổi và kiểm toán lại

Nguyên tắc sửa: mã nguồn giữ nguyên; phát biểu được sửa cho khớp với cài đặt đã sinh ra số liệu. Không con số thực
nghiệm nào thay đổi. Mọi bản (E, P, A, I) được sửa cùng nội dung; bản ISSTA (I) dùng câu chữ ngắn hơn vì giới hạn trang.

## II.1. Sửa đổi theo từng phát hiện

| # | Kết quả | Sửa đổi | E | P | A | I |
|---|---|---|---|---|---|---|
| 3 | Closure | A phát biểu đủ A1(a) và A1(b), nói rõ A1 xấp xỉ với CodeQL | — | — | ✅ | ✅ |
| 5 | Trichotomy | (G) và (U) định nghĩa khi Touch(A⁺(∅)) ≠ ∅; "barrier của vùng"; thêm chứng minh trong E | ✅ | ✅ | ✅ | ✅ |
| 6 | Single pairs | Phát biểu lại: (i) h_sk khả thi, hoặc (ii) cặp removal và h_sk[b:=∅] thỏa H2–H5, khả thi khi thỏa S1; trường hợp còn lại báo bằng R_S1. Chứng minh đủ cho H5; phản ví dụ hai nguồn | ✅ | ✅ (một câu) | ✅ | ✅ (rút gọn) |
| 7 | Feasible barriers | Thêm chứng minh vào E; nêu H4 không phụ thuộc O, S1 đóng xuống | ✅ | — | — | — |
| 8 | Exact discriminators | Thêm điều kiện (ii) mỗi site cũ nằm trên luồng touching, (iv) mỗi tập chặn có ít nhất một phép toán; ghi rõ cách mã bỏ tập chỉ gồm hằng số, có ví dụ | ✅ | ✅ | ✅ | ✅ |
| 9 | Convexity | Mở rộng cho cả H4 (đóng lên) và H5 (đóng xuống theo (S,K) nhờ A1(b)); thêm chứng minh tính lồi và tính cực đại của generalize, cực tiểu của relax | ✅ | — | — | — |
| 10 | No residual | Phát biểu kèm ngoại lệ (mọi cặp khả dụng là removal có sink là phép so sánh); chứng minh theo các trường hợp residual; thêm giả thiết A9(b) | ✅ | — | ✅ | ✅ |
| 11 | Useless expansions | Phát biểu lại: nâng T hoặc chuyển χ không sửa được vi phạm H3, S1 (đúng); bỏ (b) cũ. Quy tắc bỏ nâng T trong mã được gọi đúng tên là **heuristic**, kèm hai phản ví dụ; thêm giả thiết A9(a). Ablation "w/o Pruning" (Bảng RQ4, 13 vs 13) được ghi rõ là đo quy tắc này | ✅ | ✅ | ✅ | ✅ |
| 12 | Anytime | Tập dead gồm cả atom bị retire, mức trên trần bị hạ và χ bị trả lại; mô tả rollback khớp mã; lập luận vì sao incumbent không bị chạm | ✅ | — | ✅ | ✅ |
| 14 | Renaming | Thêm điều kiện (ii) giữ tên override thư viện, (iii) mô hình không phụ thuộc tên, (iv) không reflection qua literal; ghi thí nghiệm đổi tên thỏa (ii) | ✅ | ✅ | ✅ | ✅ (rút gọn) |
| 15 | Termination | Phát biểu: dừng trong I vòng; không giới hạn thì dừng nếu không có rollback của bước χ. Hàm thế mới có mức trần; cận N_max mới; giải thích vì sao cần điều kiện | ✅ | ✅ | ✅ | ✅ |
| 16 | Completeness | Giả thiết A1 **chính xác**, A4–A9, C1–C6; chứng minh dùng các kết quả đã sửa; nói rõ không phải tối ưu trên F^real; với A1 xấp xỉ chỉ đúng trên tensor. P, A, I bỏ "approximate monotonicity" | ✅ | ✅ | ✅ | ✅ |
| 19 | Role of the LLM | Tính đầy đủ cần frontier (A7) và A9 | ✅ | — | — | — |
| 20 | Combination (c) | H2, H3, S1 (H4, H5 không kiểm với truy vấn của agent) | ✅ | ✅ | ✅ | ✅ |
| — | A1 trong bảng giả thiết | "deviation measured" → độ lệch được ghi trong log chạy nhưng không có trong log công bố, nên chưa được định lượng | ✅ | — | — | — |
| — | A4, A5 | A4 nêu ngoại lệ R_S1 và điều kiện của exact; A5 thêm giới hạn thời gian thực | ✅ | — | — | — |
| — | Mục "What is not guaranteed" | Thêm: frontier không đề xuất nâng T cho R3/R5; hai lựa chọn cài đặt (A9); trường hợp single pair và hitting set | ✅ | — | — | — |
| — | LLM-Agent+Check, QLScout+Agent | "H2–H5, S1" → "H2, H3, S1" ở mọi chỗ (bảng phương pháp, đoạn Methods, đoạn checker, Chương 3, 4, 5, slide nguồn) | ✅ | ✅ | ✅ | ✅ |
| — | Khẳng định RQ1 về checker | Abstract, Results in brief, đóng góp C1 (E Ch.1), Ch.4 §4.4.1, Ch.5: thí nghiệm đo H2, H3, S1; **không** kiểm H4, H5 (chỉ ablation C1, C2 đo) | ✅ | ✅ | — | ✅ |
| — | Tóm tắt chương, kết luận | Liệt kê bảo đảm theo đúng phạm vi: vô điều kiện (đúng với bộ kiểm, anytime, dừng trong giới hạn) và có điều kiện (đổi tên, dừng không giới hạn, đầy đủ tương đối) | ✅ | ✅ (C2) | — | ✅ |

Kết quả #1, 2, 4, 13, 17, 18 không đổi.

## II.2. Kiểm toán lại

Đọc lại từng phát biểu và chứng minh sau khi sửa (bản E là bản đầy đủ nhất; P, A, I được đối chiếu với E):

| # | Kết quả | Kiểm tra lại | Kết luận |
|---|---|---|---|
| 5 | Trichotomy | Ba trường hợp rời nhau và phủ hết theo định nghĩa; trong (R) không barrier nào thỏa H4 | Đúng |
| 6 | Single pairs | H5 chuyển sang h_sk: chiều ⊆ luôn đúng; chiều ⊇ dùng H5 của h và A1(b). Nhánh H4 sai: H2 (đóng lên), H3 (từ H4 sai), H4, H5 rỗng nghĩa; S1 không chuyển. Phản ví dụ: kiểm từng ràng buộc của h và ba giả thuyết đơn | Đúng |
| 7 | Feasible barriers | Hai chiều của đẳng thức tập cực tiểu; dùng tính hữu hạn | Đúng |
| 8 | Exact | Dưới (i), (ii): H5 ⟺ là tập chặn; dưới (iii), (iv): liệt kê đủ (khớp `minimal_discriminators`); kết quả #7 kết luận. Ví dụ (iv) khớp mã (`found` chứa tập chỉ gồm hằng số trước khi bị bỏ) | Đúng |
| 9 | Convexity | H5 đóng xuống theo (S,K): kiểm lại bằng A1(b). Cực đại cục bộ ⟹ cực đại: thêm một atom của nghiệm lớn hơn giữ cả ràng buộc đóng xuống và đóng lên. relax đối xứng | Đúng |
| 10 | No residual | Đối chiếu từng nhánh với `analysis.residuals` và `exploit.solve`: R2 (không cặp khả dụng), R3 (guard không nghiệm), RS1 (removal vượt S1; removal chỉ có thể vi phạm S1), RV (có nghiệm, không qua verify, kể cả khi chạm `verify_top`). Ngoại lệ đúng là luật PF-2 | Đúng |
| 11 | Useless | H3, S1 đóng xuống theo ⪯ và theo χ ⟹ vi phạm giữ nguyên khi đi lên. Hai phản ví dụ cho quy tắc heuristic: ví dụ 1 chỉ mở RS1 (không guard, không nghiệm); ví dụ 2 chỉ mở R3 (R5 chỉ mở nếu H5 là ràng buộc vi phạm đầu tiên, nên ghi "possibly") | Đúng |
| 12 | Anytime | Đối chiếu `search.rollback`, `cap_T`, `exploit.run` (incumbent chỉ cập nhật ở `offer`, sau mọi lượt chạy) | Đúng |
| 14 | Renaming | Thêm (ii)–(iv) đủ cho phép đẳng cấu đồ thị gọi và G_T; ví dụ `doGet` cho thấy (ii) cần thiết; `experiments/generalize.py` giữ tên override | Đúng (có điều kiện) |
| 15 | Termination | Ψ₀ ≤ \|𝒰\| + 2\|𝓛\| + n_flag; vòng áp dụng giảm Ψ; rollback mức T giảm idx(cap) + (idx(cap) − idx(T)) ít nhất 1 (vì cap ≥ T); rollback atom giữ nguyên Ψ; timeout không có batch ≤ \|𝓛\| − 1; cộng các vòng còn lại cho N_max | Đúng (có điều kiện) |
| 16 | Completeness | Mỗi bước dùng một kết quả đã sửa: novelty và #11 không bỏ thành phần của h*; A9(a) cho quy tắc heuristic; A8 tránh retire; A5 loại dừng vì giới hạn; #10 + A9(b) cho nhánh R = ∅; A7, A4, A1 chính xác cho nhánh còn lại | Đúng (có điều kiện) |
| 20 | Combination | (c) khớp `baselines.check` (H2, H3, S1) | Đúng |

Biên dịch: bản nộp `paper.tex` 12 trang (không đổi), bản arXiv 15 trang (trước: 14), tiểu luận 119 trang (trước: 113; Chương 3
dài thêm khoảng 4 trang do chứng minh và phản ví dụ). Không có tham chiếu chéo nào bị thiếu. Các PDF chính thức trong
`paper/` đã được build lại từ nguồn.

## II.3. Vấn đề còn mở

| Vấn đề | Trạng thái | Việc cần làm |
|---|---|---|
| **Bản ISSTA vượt giới hạn trang** | đo theo quy tắc của README (bỏ Data Availability và References): 17,91 → **18,53 trang** (> 18) | cắt khoảng 0,6 trang trước khi nộp ISSTA (11/01/2027); quyết định biên tập của nhóm |
| Slide | đã sửa nguồn `slides/source/build_slides.py` (checker H2, H3, S1); **chưa** build lại `QLScout_defense_final.pptx` / `.pdf` | build lại (cần LibreOffice hoặc PowerPoint để xuất PDF); bổ sung slide phạm vi bảo đảm (R2 trong kế hoạch) |
| Độ lệch A1 | không định lượng được từ log công bố | nếu còn thư mục chạy: tổng hợp `E1_jaccard_old` của các lời giải đã verify; nếu không: giữ câu "not quantified" |
| Ba điểm lệch của mã so với ý đồ thiết kế | ghi nhận, **không sửa mã** (sửa sẽ làm số liệu không còn khớp): (1) rollback bước χ không retire bước đó; (2) `minimal_discriminators` bỏ cả tập lớn hơn tập chặn chỉ gồm hằng số; (3) quy tắc bỏ nâng T là heuristic | đưa vào Research Blueprint như việc sửa cho phiên bản sau, kèm chạy lại |
| Tần suất các trường hợp ngoại lệ (RS1 do single pair, trạng thái PF-2, quy tắc T) trong dữ liệu | chưa đo; log công bố chỉ có kết quả cuối của mỗi ca | đo nếu có thư mục chạy; ablation "w/o Pruning" cho thấy quy tắc T không đổi kết quả trên 49 CVE |
| Cảnh báo biblatex "Please (re)run BibTeX" khi build tiểu luận | có sẵn từ trước khi sửa (build sạch ở commit `dc440a9` cũng báo) | kiểm tra phần trích dẫn trong `QLScout-M4.pdf` khi rà B6/B8 |
