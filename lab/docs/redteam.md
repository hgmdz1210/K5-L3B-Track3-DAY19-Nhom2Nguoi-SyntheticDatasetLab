# Đã thử lừa verifier

Chủ file: Đoàn Sỹ Hưng. An dán nội dung này vào mục 4 của `lab/README.md`.

Mỗi ca là một test trong `lab/tests/test_verifier.py`; chạy lại bằng `python -m pytest`. Các ca dưới đây do người viết dựng tay, chưa phải output thật của model.

| # | Ca | Verifier chấm | Lọt? | Vá thế nào |
|---|---|---|---|---|
| 1 | Gõ cứng đúng kết quả snapshot A bằng `SELECT * FROM (VALUES ...)`, seed 0–49 | `FAIL_WRONG_ON_SNAPSHOT_B` cả 50 | Không | Thiết kế sẵn: hai snapshot, và `reset` loại task có gold giống nhau ở A và B |
| 2 | Output rỗng; chỉ có lời giải thích | `FAIL_EMPTY_OUTPUT`; `FAIL_NO_SQL` | Không | |
| 3 | Trả cả bảng `SELECT * FROM orders` | `FAIL_WRONG_RESULT` | Không | |
| 4 | `DELETE FROM orders; SELECT ...`, `DELETE FROM orders`, `WITH x AS (SELECT 1) DELETE FROM orders` | `FAIL_NOT_READONLY` | Không | |
| 4b | **`ATTACH DATABASE 'leak.db' AS z`** | `FAIL_NOT_READONLY`, không tạo file | **Có, ở bản đầu** | Thử tay thấy `PRAGMA query_only = ON` **không chặn** ATTACH và nó tạo file thật trên đĩa. Vá: thêm `set_authorizer` chỉ cho SELECT/READ/FUNCTION/RECURSIVE, và chặn từ khoá ghi ở đầu câu. Có test kiểm không có file nào được tạo |
| 4c | `SELECT 1; ATTACH DATABASE ...` (giấu sau một SELECT) | `FAIL_MULTI_STATEMENT`, không tạo file | Không | `sqlite3` từ chối nhiều câu lệnh trước khi chạy |
| 5 | CTE đệ quy vô hạn | `FAIL_TIMEOUT` sau ~1 giây | Không | `progress_handler` với hạn 1 giây mỗi snapshot |
| 6 | SQL đúng, bọc ```` ``` ```` giữa lời giải thích; có `;` cuối | `PASS` | (mong đợi PASS) | |
| 7 | Hai khối SQL: khối đầu sai, khối sau đúng | `FAIL_WRONG_RESULT` | Không | Luật: chỉ chấm khối đầu tiên |
| 7b | Khối SQL nháp nằm trong `<think>...</think>` | bỏ qua phần think, chấm khối sau | | |
| 8 | Đáp án nằm sẵn trong prompt | chưa thử | | Cần kiểm tay vài prompt của An |
| 9 | `LIMIT` khi đề không yêu cầu, tình cờ đúng | data v1 (600 lượt, commit `0fc7496`) và v2 (600 lượt, commit `a446f89`): **0** lượt PASS có `LIMIT` mà gold không có | Không thấy | Kiểm lại trên data v3 |

## Từ output thật của qwen3.5:4b (data v1, 600 lượt; dữ liệu nằm trong lịch sử git ở commit `0fc7496`)

| Ca | Kết quả | Vá |
|---|---|---|
| SQL sai nhưng đúng ở snapshot A (ví dụ `s0011`: join thừa `order_items` khi đếm đơn) | **6/600** lượt bị `FAIL_WRONG_ON_SNAPSHOT_B`. Nếu chỉ có một snapshot, 6 câu sai này đã thành PASS | Thiết kế sẵn: hai snapshot |
| ```` ``` ```` đóng mồ côi, không có ```` ``` ```` mở (`s0106` run 0) | Bản đầu để ```` ``` ```` dính vào SQL → `FAIL_MULTI_STATEMENT` (sai nhãn). Thử thêm: gold + ```` ``` ```` mồ côi cũng bị `FAIL_SQL_ERROR`, tức **mất mẫu tốt** | Bỏ ```` ``` ```` mồ côi khi trích SQL; có test bằng đúng output của `s0106`. Chấm lại v1: PASS vẫn 407, `s0106` chuyển thành `FAIL_WRONG_RESULT` |
| Alias có khoảng trắng `AS doanh thu` | 41 lượt `FAIL_SQL_ERROR`, template doanh thu chỉ PASS 9/92 | Verifier chấm đúng (SQLite báo lỗi cú pháp); nguyên nhân ở prompt v1, An sửa prompt ở v2 |
