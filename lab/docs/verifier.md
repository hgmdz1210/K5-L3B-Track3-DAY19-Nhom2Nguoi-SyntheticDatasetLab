# Verifier kiểm gì

Chủ file: Đoàn Sỹ Hưng. An dán nội dung này vào mục 3 của `lab/README.md`.

**Environment** (`lab/env.py`, `lab/tasks.py`): `reset(seed)` dựng DB SQLite in-memory 4 bảng (customers, products, orders, order_items) và một câu hỏi tiếng Việt từ 9 template, 3 tier. Một episode có một bước: model trả một câu `SELECT`. Mỗi seed có hai snapshot dữ liệu, A và B, cùng schema, dữ liệu khác nhau (`random.Random(f"{seed}-A")`, `f"{seed}-B"`), và snapshot C = dữ liệu của B cộng ca biên: mỗi thành phố thêm một khách chưa có đơn nào. C chỉ dùng để chấm, không đổi prompt hay `gold_sql`.

**Task lành:** `reset` chỉ trả task khi kết quả gold ở A không rỗng **và khác** kết quả gold ở B; không thì bốc lại (tất định). Hệ quả: tỉ lệ tier thực tế lệch so với `TIER_WEIGHTS` 30/40/30. Trên seed 0–149 (dataset): easy 26, medium 65, hard 59 (17/43/39%). Bản nháp đầu tiên đã chỉ có 24% easy (ngẫu nhiên); thêm vào đó 17/150 seed phải bốc lại, 13 bản nháp bị loại là câu easy (câu đếm hay ra cùng số ở hai snapshot).

**v3:** comment schema liệt kê giá trị hợp lệ của `city`, `category`, `status`; câu hỏi quý ghi rõ tháng. Chỉ đổi chữ: tier, `gold_sql`, `ordered` của seed 0–149 giống hệt v2.

**Verifier** (`lab/verifier.py`), theo thứ tự:

1. Output rỗng → `FAIL_EMPTY_OUTPUT`.
2. Bỏ `<think>...</think>`; lấy khối ```` ```sql ```` **đầu tiên**; không có khối thì lấy từ dòng đầu tiên bắt đầu bằng từ khoá SQL tới hết và bỏ các dấu ```` ``` ```` mồ côi. Không có gì → `FAIL_NO_SQL`.
3. Bắt đầu bằng từ khoá ghi (`DELETE`, `ATTACH`, `PRAGMA`, ...) → `FAIL_NOT_READONLY`.
4. Chạy trên DB mới mỗi lần, có `PRAGMA query_only`, **authorizer chỉ cho SELECT/READ/FUNCTION/RECURSIVE**, giới hạn 1 giây mỗi snapshot. Nhiều câu lệnh → `FAIL_MULTI_STATEMENT`; ghi hoặc ATTACH → `FAIL_NOT_READONLY`; quá giờ → `FAIL_TIMEOUT`; mọi lỗi khác, kể cả exception lạ → `FAIL_SQL_ERROR`.
5. So kết quả với gold: số làm tròn 6 chữ số (int và float coi như nhau), bỏ qua thứ tự hàng trừ task `ordered`, **không** so tên cột. Sai ở A → `FAIL_WRONG_RESULT`; đúng ở A mà sai ở B → `FAIL_WRONG_ON_SNAPSHOT_B`; đúng ở A và B mà sai ở C → `FAIL_WRONG_ON_EDGE_CASES`.

**Giới hạn đã biết:**

- Chỉ kiểm **kết quả**, không kiểm SQL viết có hợp lý không: một câu SQL lòng vòng mà ra đúng kết quả ở cả hai snapshot vẫn PASS.
- Thứ tự cột phải khớp câu hỏi; tên cột thì không kiểm.
- Không có khối ```` ``` ```` mà có lời giải thích **sau** câu SQL → thường thành `FAIL_SQL_ERROR` (mất mẫu tốt).
- `SELECT * FROM pragma_table_info(...)` bị chặn và ghi `FAIL_NOT_READONLY` dù chỉ đọc (authorizer chặn mọi PRAGMA). Không task nào cần nó.
- Hai snapshot chỉ bắt được hằng số gõ cứng nếu kết quả ở A và B khác nhau; điều này được `reset` bảo đảm, nhưng một câu SQL sai mà tình cờ đúng ở cả hai snapshot vẫn lọt. Data v3 có đúng loại này (JOIN thường thay LEFT JOIN, xem `redteam.md`); snapshot C vá riêng ca khách 0 đơn. Ca biên khác (sản phẩm chưa bán, tháng không có đơn) chưa có.

Chạy lại toàn bộ test: `python -m pytest` (gồm lời giải tham chiếu của 200 seed và test pipeline của An trong `lab/test_pipeline.py`).
