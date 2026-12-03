# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `Nhom2Nguoi`
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): repo https://github.com/hgmdz1210/K5-L3B-Track3-DAY19-Nhom2Nguoi-SyntheticDatasetLab, code trong `lab/`, dataset trong `data/`, README một trang ở `lab/README.md`
- Task nhóm chọn: text-to-SQL trên DB SQLite nhỏ tự sinh (miền cửa hàng). Model nhận schema + câu hỏi tiếng Việt, trả một câu `SELECT`; verifier chạy câu đó trên hai snapshot dữ liệu và so với kết quả của lời giải tham chiếu.

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Đoàn Sỹ Hưng | 2A202603990 | Environment + Verifier |
|   2 | Phạm Thanh An | 2A202603913 | Dataset và README |
|   3 |           |      |     |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## DoanSyHung-2A202603990

### Phần việc phụ trách

Phần 1 (environment, verifier): `lab/env.py`, `lab/tasks.py`, `lab/verifier.py`, `lab/tests/`, `lab/docs/verifier.md`, `lab/docs/redteam.md`.

### Đóng góp cụ thể

- Environment: `reset(seed)` dựng DB SQLite in-memory 4 bảng và một câu hỏi tiếng Việt từ 9 template (3 tier). Mỗi seed có hai snapshot dữ liệu A/B; `reset` chỉ trả task có kết quả gold không rỗng và khác nhau giữa A và B. v3: schema liệt kê giá trị hợp lệ của city/category/status, câu hỏi quý ghi rõ tháng (gold không đổi).
- Verifier: lấy khối SQL đầu tiên (bỏ `<think>` và ```` ``` ```` mồ côi), chặn lệnh ghi bằng `query_only` + authorizer chỉ cho đọc, giới hạn 1 giây, so kết quả với gold trên ba snapshot: A, B, và C (= B + mỗi thành phố một khách chưa có đơn). Chi tiết: `lab/docs/verifier.md`.
- Ca đã thử lừa: `ATTACH DATABASE 'leak.db' AS z` lọt qua `PRAGMA query_only` ở bản đầu và tạo file thật trên đĩa; vá bằng `set_authorizer` chỉ cho SELECT/READ/FUNCTION/RECURSIVE, có test kiểm không tạo file. Các ca khác (hằng số gõ cứng, DELETE, CTE vô hạn, hai khối SQL, đáp án trong prompt, LIMIT may mắn): `lab/docs/redteam.md`.
- Từ output thật của qwen: data v1 có 6/600 lượt sai chỉ bị snapshot B bắt; ```` ``` ```` mồ côi (`s0106`) làm mất mẫu tốt, đã vá. Data v3: JOIN thường thay LEFT JOIN PASS giả 3 lượt (`s0026` lượt 2, 3; `s0008` lượt 2) vì A và B không có khách 0 đơn; thử gold đổi JOIN thì lọt 19/24 task loại này. Vá bằng snapshot C và mã `FAIL_WRONG_ON_EDGE_CASES`; chấm lại v3: PASS 145 → 142, giữ 118 → 115.
- AI coding assistant: dùng Claude Code để viết code, test và tài liệu; tôi đã đọc lại và giải thích được verifier kiểm gì.

### Bằng chứng

- Commit `61508de` (khung thư mục), `f88edfb` (environment + verifier + test), `cdc2e6a` (bỏ ```` ``` ```` mồ côi, kết quả red-team trên data v1), `16ccdb3` (đổi chữ template v3), `f557afb` (snapshot C).
- Chạy lại: `python -m pytest` → 57 test, gồm lời giải tham chiếu của 200 seed đều PASS, 50 seed bị bắt khi gõ cứng hằng số, output thật `s0026` lượt 3 bị `FAIL_WRONG_ON_EDGE_CASES`, và test pipeline của An.
- Kiểm tay 15 mẫu (8 PASS, 7 FAIL; không trùng tập của An; chọn bằng `random.Random(2603990)` trên data đã chấm lại với snapshot C): tôi tự đọc từng câu SQL, **đồng ý verifier 15/15**, chi tiết trong `data/audit_hung.csv`. Có `s0008` lượt 2 (RIGHT JOIN bỏ khách chưa có đơn) bị snapshot C bắt đúng; `s0010` lượt 2 thiếu ngoặc quanh OR nên điều kiện «hoàn thành» chỉ áp cho tháng 9. Giới hạn: 15 mẫu không có ca `FAIL_WRONG_ON_SNAPSHOT_B`.

## PhamThanhAn-2A202603913

### Phần việc phụ trách

Phần 2 (dataset và README): `lab/model.py`, `lab/generate.py`, `lab/filter.py`, `lab/test_pipeline.py`, `lab/config.json`, `lab/README.md`, và mọi file trong `data/` trừ `data/audit_hung.csv`.

### Đóng góp cụ thể

- Gọi `qwen3.5:4b` qua Ollama, tắt thinking bằng `reasoning_effort: none`. Sinh 150 task × 4 lượt, chấm bằng `verify`, dedupe bằng `normalize_sql`.
- v1: 407/600 PASS, giữ 310; 42 lượt lỗi do alias `AS doanh thu`. v2: 390/600 PASS, giữ 323; prompt cấm alias có khoảng trắng nhưng gây lỗi bỏ dấu trong giá trị chuỗi. v1: commit `0fc7496`, v2: commit `a446f89`.
- v3: sửa prompt để giữ dấu giá trị, ghi `stats.json` với LF và thêm hai test; sinh 50 task × 4 lượt, ban đầu được 145/200 PASS và giữ 118; sau bản vá snapshot C của Hưng (`f557afb`), chấm lại raw được 142/200 PASS và giữ 115, loại ba lượt JOIN sai mà không sinh lại. Trên cùng seed 0–49, v2 đạt 125/200 PASS.
- AI chọn và đối chiếu 15 mẫu v3: trước bản vá đồng ý verifier 14/15; sau chấm lại đồng ý 15/15, vì `s0026` lượt 3 dùng JOIN thường nay bị `FAIL_WRONG_ON_EDGE_CASES`. Chi tiết ở `data/audit_an.csv`; An chưa kiểm tay các mẫu này.
- AI coding assistant: dùng Cursor cho pipeline ban đầu; Codex thực hiện thay đổi v3, chạy model và đánh giá 15 mẫu.

### Bằng chứng

- Commit `0fc7496` (pipeline và data v1), `49fe645` (sửa prompt), `a446f89` (data v2 và README); v3: `7e37650`; chấm lại sau snapshot C: `5cf6f02`.
- Chạy lại: `python lab/generate.py --n 50 --k 4`, `python lab/filter.py --in data/raw.jsonl --out data`, `python -m pytest` (57 test). Chấm lại v1 hoặc v2: checkout commit tương ứng.
- Họ tên: Phạm Thanh An; MSSV: `2A202603913` (An cung cấp và yêu cầu cập nhật).
