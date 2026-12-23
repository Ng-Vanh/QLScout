# Matrix of Novelty

Ma trận cho biết với mỗi nhóm công trình liên quan: QLScout **kế thừa** gì, công trình đó còn **hạn chế** gì (theo các
khoảng trống G1–G6 ở §2.3.2 của tiểu luận), QLScout **đóng góp mới** gì để giải quyết hạn chế đó, và bằng chứng nằm ở
đâu.

Nguồn: Bảng 2.1 (`tab:compare`) của tiểu luận, Bảng `tab:related` của bài báo, và các bản PDF trong thư mục này (xem
[README.md](README.md)).

**Các khoảng trống:**
- G1: tính đúng phụ thuộc LLM;
- G2: không có bảo đảm hình thức cho truy vấn taint;
- G3: tiêu chí chấp nhận quá lỏng;
- G4: không gian giả thuyết cố định hoặc không có cấu trúc;
- G5: chi phí tỉ lệ với số ứng viên;
- G6: thất bại không kèm giải thích.

## 1. Ma trận

| Công trình | Kế thừa | Hạn chế (khoảng trống) | Đóng góp mới của QLScout | Bằng chứng |
|---|---|---|---|---|
| **QLCoder** (ICLR 2026) | bài toán sinh truy vấn CodeQL từ CVE; tiêu chí hai phiên bản; benchmark CWE-Bench-Java và kết quả công bố theo từng CVE (commit `b879ac2`) | LLM viết toàn bộ truy vấn, nên lỗi của LLM thành lỗi kết quả (G1); không bảo đảm (G2); chỉ có tiêu chí hai phiên bản (G3); mỗi lượt chạy chỉ kiểm một ứng viên (G5); thất bại không kèm giải thích (G6) | LLM chỉ đề xuất atom; mọi truy vấn được chấp nhận đều đã qua lượt chạy thật và các ràng buộc H2–H5, S1; evidence tensor đánh giá nhiều giả thuyết trong một lượt chạy; từ chối kèm chứng chỉ | `prop:llm`; tab:rq1 (độ chính xác 86,5 %); `tab:refusals` |
| **IRIS** (ICLR 2025) | CWE-Bench-Java; ý tưởng dùng LLM gán nhãn source và sink | không kiểm theo từng bản vá (G3); không gian chỉ gồm nhãn (G4) | atom có căn cứ trong facts của bản vá; ngôn ngữ giả thuyết mở rộng theo tầng | §3.3, §3.5; tab:alerts (số cảnh báo ít hơn hai bậc độ lớn) |
| **Irsan et al., CQLLM, QLPro, DNA** | sinh truy vấn từ commit sửa lỗi, CWE hoặc advisory | truy vấn dạng văn bản tự do; chỉ kiểm bằng biên dịch hoặc thực thi (G1, G3, G4) | không gian giả thuyết có cấu trúc (dàn đặc tả taint) và tiêu chí chấp nhận nhân quả | §3.1–3.5 |
| **KNighter, SemWeaver** | kiểm checker do LLM sinh trên bản vá | checker dạng tự do; không bảo đảm (G1, G2) | chứng minh tính đúng đối với bộ kiểm, với mọi đầu ra của LLM | `prop:llm`, THEOREM_AUDIT §1 |
| **MoCQ** | dùng phản hồi của bộ phân tích để sửa mẫu do LLM viết | mẫu dạng tự do, mỗi lượt chạy một ứng viên (G4, G5) | residual có vị trí chỉ đúng chỗ cần mở rộng; đánh giá theo lô (evidence tensor) | §3.3, §3.5 |
| **TyPatch** | biến bản vá thành luật kiểm tra | chỉ luật typestate, chỉ kernel (G4) | ngôn ngữ đặc tả taint liên thủ tục, độc lập ngôn ngữ (Java, Python) | §3.1–3.2; `tab:rq6` (thăm dò) |
| **VulFix2Rule** | coi bản vá là một đặc tả; kiểm luật trên hai phiên bản và chặn số cảnh báo | chỉ luật cú pháp trong một hàm; không kiểm bản vá có phải nguyên nhân khiến cảnh báo biến mất (G3) | H4 (khi truy vấn có barrier: bỏ barrier thì luồng phải quay lại, kiểm bằng can thiệp), H5 (phân biệt với check cũ), S1 (chặn số cảnh báo) cho truy vấn taint liên thủ tục | `tab:constraints`; ablation (H4, H5 chưa có ý nghĩa thống kê) |
| **MVP, MOVERY, Patch2QL, FIRE, Getafix** | chữ ký và mẫu rút từ lỗi và bản vá; PatchSig làm baseline | khớp mẫu cú pháp; dễ chấp nhận sai (G3) | ràng buộc chấp nhận dựa trên luồng và lượt chạy thật | tab:rq1 (PatchSig đạt 55,4 %) |
| **Merlin, Seldon, InspectJS** | suy luận đặc tả source, sink, sanitizer trên nhiều chương trình | không gian cố định gồm các nhãn; ràng buộc mềm (G4) | ngôn ngữ mở rộng được (atom, dạng, ngữ nghĩa cấu trúc) với điều kiện nhận C1–C6 | §3.5, `thm:completeness` |
| **ALPS, ProSynth, EGS** | tổng hợp chương trình Datalog từ ví dụ; version space | cần ví dụ do người dùng cung cấp | ví dụ được sinh tự động từ hai phiên bản của bản vá; không đọc nhãn tham chiếu khi tìm kiếm | FR1, §3.1 |
| **LLift** | bộ phân tích giữ quyền quyết định, LLM chỉ trả lời câu hỏi cố định | không sinh truy vấn | LLM đề xuất atom trong vòng tìm kiếm; quyết định chấp nhận vẫn do lượt chạy thật | `cor:llm` |
| **Column generation** (Lübbecke, Desrosiers 2005) | tách bài toán chủ (khai thác một vùng) và bài toán định giá (mở rộng theo residual) | — | áp dụng cho tổng hợp truy vấn taint (RGX) | §3.4–3.5 |
| **UCB1** (Auer et al. 2002) | lập lịch các họ bộ sinh như bài toán multi-armed bandit | — | dùng trong bộ lập lịch của RGX | §3.6 |

## 2. Những gì QLScout chưa làm tốt hơn

- **Độ phủ:** một mình QLScout giải ít CVE hơn kết quả công bố của QLCoder (45 so với 82 trên D-QLC), chủ yếu do giới hạn
  thời gian của bộ phân tích.
- **QLScout+Agent:** vượt kết quả công bố của QLCoder (69,2 % so với 50,9 %), nhưng không hơn một agent cùng mô hình có
  cùng bộ kiểm (34 = 34). Phần đóng góp riêng của tìm kiếm là 41 % câu trả lời đi kèm bảo đảm và nhãn H6.
- **H4, H5:** chưa có bằng chứng thống kê rằng hai ràng buộc này cải thiện kết quả (THEOREM_AUDIT §2.4).
- **Nhãn tham chiếu:** chưa có nhãn độc lập với bản vá (GROUND_TRUTH.md).
