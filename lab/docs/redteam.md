# Đã thử lừa verifier

Chủ file: Đoàn Sỹ Hưng. An dán nội dung này vào mục 4 của `lab/README.md`.

Mỗi ca là một test trong `lab/tests/test_verifier.py`; chạy lại bằng `python -m pytest`. Bảng đầu là ca do người viết dựng tay; bảng sau là ca lộ ra từ output thật của qwen.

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
| 8 | Đáp án nằm sẵn trong prompt | `lab/test_pipeline.py` kiểm prompt của seed 0–39 không chứa `gold_sql`; Hưng kiểm thêm cả 200 prompt trong `data/raw.jsonl` v3: **0** prompt chứa `gold_sql`. Prompt chỉ có schema và câu hỏi, không có dữ liệu nên không lộ kết quả | Không | |
| 9 | `LIMIT` khi đề không yêu cầu, tình cờ đúng | data v1 (600 lượt, commit `0fc7496`) và v2 (600 lượt, commit `a446f89`): **0** lượt PASS có `LIMIT` mà gold không có | Không thấy | Data v3 (200 lượt): cũng **0** |

## Từ output thật của qwen3.5:4b (v1: 600 lượt, commit `0fc7496`; v3: 200 lượt, thư mục `data/`)

| Ca | Kết quả | Vá |
|---|---|---|
| SQL sai nhưng đúng ở snapshot A (ví dụ `s0011`: join thừa `order_items` khi đếm đơn) | **6/600** lượt bị `FAIL_WRONG_ON_SNAPSHOT_B`. Nếu chỉ có một snapshot, 6 câu sai này đã thành PASS | Thiết kế sẵn: hai snapshot |
| ```` ``` ```` đóng mồ côi, không có ```` ``` ```` mở (`s0106` run 0) | Bản đầu để ```` ``` ```` dính vào SQL → `FAIL_MULTI_STATEMENT` (sai nhãn). Thử thêm: gold + ```` ``` ```` mồ côi cũng bị `FAIL_SQL_ERROR`, tức **mất mẫu tốt** | Bỏ ```` ``` ```` mồ côi khi trích SQL; có test bằng đúng output của `s0106`. Chấm lại v1: PASS vẫn 407, `s0106` chuyển thành `FAIL_WRONG_RESULT` |
| Alias có khoảng trắng `AS doanh thu` | 41 lượt `FAIL_SQL_ERROR`, template doanh thu chỉ PASS 9/92 | Verifier chấm đúng (SQLite báo lỗi cú pháp); nguyên nhân ở prompt v1, An sửa prompt ở v2 |
| **v3, PASS giả:** JOIN thường thay LEFT JOIN ở câu "mỗi khách có bao nhiêu đơn, kể cả khách chưa có đơn nào" (`s0026` lượt 2, 3; `s0008` lượt 2) | Bản cũ cho **PASS**: ở snapshot A và B không có khách 0 đơn trong thành phố đó nên bỏ họ đi vẫn ra đúng. Thử gold đổi LEFT JOIN → JOIN trên seed 0–199: **lọt 19/24** task loại này | **Có, ở bản cũ.** Thêm snapshot C (= B + mỗi thành phố một khách chưa có đơn) và mã `FAIL_WRONG_ON_EDGE_CASES`. Test bằng đúng output của `s0026` lượt 3, gold đổi JOIN trên cả 24 task, và `COUNT(*)` thay `COUNT(o.id)`. Chỉ sửa verifier, không đổi prompt nên không sinh lại. Chấm lại v3: PASS 145 → **142**, giữ lại sau dedupe 118 → **115**, 3 lượt `FAIL_WRONG_ON_EDGE_CASES` |
