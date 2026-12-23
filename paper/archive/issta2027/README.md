> **Đã lưu trữ ngày 23/12/2026, không cập nhật.** Bản chính thức của bài báo là
> [`paper/QLScout-submission.pdf`](../../QLScout-submission.pdf). Bản ISSTA này giữ câu chữ cũ (phạm vi của barrier, A8, giới
> hạn liệt kê barrier, so sánh khi được từ chối chưa sửa). Lịch dưới đây là dự kiến cũ; nơi nộp chỉ chốt sau khi thống nhất với
> giảng viên. Để biên dịch lại: `latexmk -pdf issta.tex` trong thư mục này.

# Nộp ISSTA 2027 và lộ trình Phương án 2

Tài liệu nội bộ của nhóm M4, dùng để trao đổi với thầy Huỳnh Quyết Thắng. Gồm 3 phần:

1. Hướng dẫn nộp bản hiện tại (Phương án 1) vào ISSTA 2027.
2. Lộ trình Phương án 2: bổ sung các thực nghiệm mà review đề xuất, để dùng trong vòng sửa lớn (major revision).
3. Việc cần sửa trong bài khi có kết quả Phương án 2.

## 1. ISSTA 2027: quy định và trạng thái bản nộp

Nguồn: trang call for papers chính thức, https://conf.researchr.org/track/issta-2027/issta-2027-research-papers
(đọc ngày 11/12/2026; phải đọc lại trước khi nộp).

| Mục | Quy định | Trạng thái của `issta.tex` |
|---|---|---|
| Template | `\documentclass[acmsmall,screen,review,anonymous]{acmart}` | đúng |
| Giới hạn trang | 18 trang, **tính cả appendix**, không tính mục Data Availability và References; vượt là bị loại ngay | **18,5 trang** sau khi sửa phần lý thuyết theo kiểm toán 17/12/2026 ([Evidence/THEOREM_AUDIT.md](../../../Evidence/THEOREM_AUDIT.md)); trước đó 17,9 trang. **Đang vượt giới hạn khoảng 0,5 trang, phải cắt trước khi nộp**; đo lại sau mỗi lần sửa, xem bên dưới |
| Ẩn danh hai chiều | không lộ tên tác giả trong bài và metadata PDF; tự trích dẫn ở ngôi thứ ba | tác giả là "Anonymous Author(s)"; cần kiểm metadata PDF trước khi nộp |
| Artifact | ẩn danh, qua https://anonymous.4open.science/ hoặc mục Supplementary Materials | link trong bài mới là placeholder: `anonymous.4open.science/r/QLScout-ISSTA27` |
| Data Availability | mục riêng trước References | đã có |
| Dùng AI trong phương pháp | phải mô tả chi tiết trong phần methods | đoạn *Use of LLMs in the method* trong mục Setup |
| Dùng AI để viết bài | theo ACM Policy on Authorship (bản 14/05/2026) | **chưa có**: nhóm và thầy cần quyết định cách khai báo (thường đặt trong Acknowledgments của bản camera-ready) |
| Số bài mỗi tác giả | tối đa 7 bài | không ảnh hưởng |

**Mốc thời gian (AoE, UTC−12):**

| Ngày | Việc |
|---|---|
| Thứ Sáu 08/01/2027 | đăng ký abstract (bắt buộc), trên https://issta2027.hotcrp.com/ |
| Thứ Hai 11/01/2027 | nộp toàn văn |
| 22–25/03/2027 | phản hồi của tác giả (author response) |
| Thứ Ba 20/04/2027 | thông báo vòng 1: Accept, Major Revision hoặc Reject |
| Thứ Năm 20/05/2027 | nộp bản sửa (4 tuần sau thông báo) |
| Thứ Năm 17/06/2027 | thông báo cuối |
| Thứ Năm 22/07/2027 | bản camera-ready |
| 07–10/09/2027 | hội nghị, Singapore |

Bài được 2 reviewer chấm trước; nếu cả 2 đều tiêu cực thì bị từ chối sớm, ngược lại có thêm reviewer thứ 3.
Major Revision đi kèm danh sách mục phải sửa, được coi như một "hợp đồng" giữa reviewer và tác giả. Bản sửa phải
xử lý từng mục, hoặc giải thích vì sao không làm.

**Kiểm tra trước khi nộp:**

```bash
cd paper/latex/issta
latexmk -pdf issta.tex           # không lỗi, không cảnh báo undefined
```

- [ ] Đo lại số trang tính giới hạn: build một bản đã bỏ mục Data Availability và References; bản đó phải ≤ 18 trang.
- [ ] Tạo repo ẩn danh trên anonymous.4open.science từ repo này, thay link trong mục Data Availability.
- [ ] Kiểm metadata PDF (`pdfinfo issta.pdf`): không có tên tác giả.
- [ ] Nếu đã đăng bản arXiv: không nhắc đến nó trong bài. CFP không nói về preprint, cần hỏi chair nếu chưa rõ.
- [ ] Thống nhất cách khai báo AI hỗ trợ viết bài.
- [ ] Mọi thay đổi nội dung phải sửa ở cả `issta/body.tex` và `../body.tex`.

## 2. Lộ trình Phương án 2

### Mục tiêu

Phương án 2 trả lời trực tiếp 3 câu hỏi mà review cho là rủi ro lớn nhất khi phản biện. Reviewer ISSTA gần như chắc
chắn cũng sẽ hỏi các câu này.

| # | Câu hỏi | Hiện trạng trong bài | Phương án 2 |
|---|---|---|---|
| P2.1 | So sánh với QLCoder có công bằng không? | QLCoder **không chạy lại**; chỉ so với kết quả công bố (Claude, CodeQL 2.22.2) | chạy lại QLCoder với **cùng mô hình** (DeepSeek-V4-Flash) và **CodeQL 2.27.4** trên D-test-J60 (49 CVE) |
| P2.2 | Precision 100 % trên Python có phải do cấu tạo? | GT Python (`code/qlscout/experiments/data/gt_python.csv`, 227 dòng) sinh bằng luật AST (`reviewer = ast-rule`) từ các hàm bị sửa, gần trùng vùng thay đổi mà H2–H3 dùng | xây **GT Python độc lập**: 2 người gán nhãn độc lập, không nhìn vùng thay đổi, đo Cohen's kappa, phân xử bất đồng |
| P2.3 | QLScout đơn lẻ giải ít hơn QLCoder (28 % so với 51 %): do phương pháp hay do máy? | 55–63 % ca từ chối là hết giới hạn thời gian trên máy 4 lõi | chạy lại các ca từ chối do hết thời gian trên máy nhiều lõi hơn, hoặc có cache truy vấn theo repo |

Các mục bổ sung, làm nếu còn thời gian:

| # | Việc | Lý do |
|---|---|---|
| P2.4 | Ablation trên toàn D-QLC (160 CVE) thay vì 49 | nhiều thành phần hiện chưa có ý nghĩa thống kê sau Holm (batch p = 0,12; các thành phần khác p ≥ 0,11) do mẫu nhỏ |
| P2.5 | So mô hình mạnh hơn (DeepSeek-V4-Pro) trên **cùng tập CVE** đủ lớn | hiện chỉ có 25 CVE chung, quá ít để kết luận |
| P2.6 | Báo cáo riêng các CVE công bố sau ngày cắt dữ liệu huấn luyện của DeepSeek-V4 | review nêu nguy cơ nhiễm dữ liệu; hiện mới tách theo năm 2025 |

### Nguồn lực cần thầy hỗ trợ

Đây là các mục nhóm đã đề nghị trong phản hồi review (Phương án 2). Các con số dưới đây là ước lượng, cần tính lại
khi có báo giá và máy cụ thể.

| Nguồn lực | Dùng cho | Ước lượng |
|---|---|---|
| Máy nhiều lõi (≥ 16 lõi, ≥ 64 GB RAM) hoặc nhiều phiên Kaggle hơn | P2.3, P2.4 | các ca từ chối do hết thời gian trên D-QLC, cộng ablation trên 160 CVE |
| Kinh phí API LLM | P2.1, P2.4, P2.5 | các agent cùng mô hình của nhóm tốn khoảng 721k–730k token cho mỗi ca giải được (bảng chi phí của bài); mức tiêu thụ của QLCoder chưa đo, cần chạy thử 3 CVE để ước lượng; 49 CVE × 3 lần chạy |
| 2 người gán nhãn có kinh nghiệm bảo mật Python, cộng 1 người phân xử | P2.2 | 50 CVE của D-test-P |

### Kế hoạch theo tuần

Bài nộp ngày 11/01/2027. Kết quả vòng 1 có ngày 20/04/2027, sau đó chỉ còn 4 tuần để sửa. Vì vậy Phương án 2 phải
**gần xong trước 20/04**; 4 tuần sửa chỉ dành để viết lại bài.

| Thời gian | Việc | Người phụ trách | Sản phẩm |
|---|---|---|---|
| 12–24/01/2027 | Viết hướng dẫn gán nhãn GT Python (định nghĩa hàm có lỗ hổng, không cho xem diff hay vùng thay đổi); chọn 2 người gán nhãn; gán thử 5 CVE và chỉnh hướng dẫn | | `code/qlscout/experiments/data/gt_python_guide.md` |
| 12–31/01/2027 | Đưa QLCoder chạy được với DeepSeek-V4-Flash và CodeQL 2.27.4. QLCoder dùng Claude Code và MCP, nên phải kiểm tra trước cách thay mô hình; thử trên 3 CVE hiệu chuẩn | | runner `qlcoder_rerun` trong `code/qlscout/experiments/baselines.py` |
| 25/01–21/02/2027 | Gán nhãn độc lập 50 CVE Python; tính kappa; phân xử bất đồng | | `gt_python_independent.csv`, báo cáo kappa |
| 01/02–07/03/2027 | Chạy lại QLCoder trên 49 CVE của D-test-J60, 3 lần; chấm bằng đúng bộ chấm T1 | | đơn vị chạy mới trong `kaggle_units.json` |
| 01/02–21/03/2027 | Chạy lại các ca từ chối do hết thời gian trên máy nhiều lõi (P2.3); nếu còn máy thì làm P2.4, P2.5 | | đơn vị chạy mới |
| 22–25/03/2027 | **Author response**: báo đã có hoặc sắp có các kết quả trên nếu reviewer hỏi | | phản hồi tác giả |
| 26/03–19/04/2027 | Chấm lại Python với GT mới; tính lại thống kê (`stats_report.py`, thêm các họ so sánh mới); viết sẵn các đoạn sẽ thay trong bài | | `stats.json` mới, bản nháp các đoạn sửa |
| 20/04–20/05/2027 | Nếu Major Revision: đưa kết quả vào bài theo từng mục reviewer yêu cầu, viết thư trả lời từng mục | | bản sửa và thư trả lời |
| Nếu bị Reject | Đưa Phương án 2 vào bài và nộp nơi khác: ACM TOSEM (nộp lúc nào cũng được), hoặc hội nghị có hạn nộp sau 20/04/2027 (FSE 2028, OOPSLA 2028 vòng 1; cần tra hạn). ASE 2027 (10/03) và OOPSLA 2027 vòng 2 (07/04) hết hạn trước ngày ISSTA thông báo, và không được nộp trùng | | |

### Tiêu chí chấp nhận kết quả

Kết quả được báo cáo **dù tốt hay xấu**, đúng nguyên tắc báo cáo kết quả âm mà review đánh giá cao.

- **P2.1:** so sánh ghép cặp (McNemar chính xác, Holm) QLScout+Agent với QLCoder chạy lại trên cùng 49 CVE.
  Báo cáo cả success, precision và false accepts. Nếu QLCoder chạy lại tốt hơn QLScout+Agent thì nói rõ, và định vị
  bài vào độ tin cậy, khả năng giải thích và chi phí.
- **P2.2:** kappa ≥ 0,6 mới dùng GT mới làm kết quả chính; nếu thấp hơn thì báo cáo cả hai GT. Precision Python
  tính lại với GT mới, kèm khoảng tin cậy Wilson.
- **P2.3:** báo cáo riêng số ca từ chối do hết thời gian chuyển thành giải được, và số ca vẫn từ chối vì
  *unexplained* hoặc *spec-gap*.

## 3. Những chỗ cần sửa trong bài khi có Phương án 2

| Kết quả | Mục trong `issta/body.tex` | Sửa |
|---|---|---|
| P2.1 | Setup (*Methods*, dòng "QLCoder is not re-run"); RQ2 (*Combination*, *Answer to RQ2*, *Threats specific to RQ2*); bảng RQ1; Threats; Conclusion; abstract | thêm dòng "QLCoder (re-run)"; thay câu "is not re-run" bằng mô tả lần chạy lại; giữ cột kết quả công bố để đối chiếu |
| P2.2 | Setup (*Ground truth and metric*); RQ1 (*Python*, bảng Python); Threats (*Construct*); abstract | thay câu "Python precision is not independent evidence" bằng kết quả trên GT độc lập và kappa |
| P2.3 | RQ2 (*Search alone*); Threats; Conclusion | thêm kết quả trên máy nhiều lõi; tách rõ phần do phương pháp và phần do hạ tầng |
| P2.4, P2.5 | RQ4 (bảng ablation, *Role of the LLM*); Summary (bảng giả thuyết) | thay số 49 CVE bằng 160 CVE; cập nhật p sau Holm |
| P2.6 | Threats (*External*) | thêm kết quả riêng cho CVE sau ngày cắt dữ liệu |
| Mọi mục | Data Availability; `../body.tex`; tiểu luận; README của artifact | cập nhật mô tả dữ liệu và kết quả mới |

Thêm nội dung sẽ làm vượt giới hạn 18 trang (hiện còn dư khoảng nửa trang). Nếu thiếu chỗ, rút gọn theo thứ tự:
bảng các phương pháp so sánh (gộp vào đoạn *Methods*), Related work, chứng minh Theorem (d) (giữ phác thảo).
