# LAB 19 · Text-to-SQL trên SQLite: environment, verifier, dataset

<!-- Chủ file: Phạm Thanh An. Số ở mục 5 chép từ data/stats.json sau filter. -->

## 1. Task và ý tưởng

Model nhỏ nhận schema cửa hàng (khách, sản phẩm, đơn, dòng đơn) và một câu hỏi tiếng Việt, trả về một câu `SELECT` cho SQLite. Việc này đáng làm vì chấm được bằng code, không tốn API, và độ khó chỉnh được bằng đếm, join, group by, subquery.

## 2. Environment và cách chạy lại

`reset(seed)` và `step` nằm ở `lab/env.py` (task ở `lab/tasks.py`). `verify` và `normalize_sql` nằm ở `lab/verifier.py`. Model, prompt và lần gọi Ollama nằm ở `lab/model.py`.

```text
python lab/generate.py --n 150 --k 4
python lab/filter.py --in data/raw.jsonl --out data
python -m pytest
```

`generate.py` chỉ thêm cuối `data/raw.jsonl`; chạy lại cùng lệnh thì bỏ qua lượt đã có. `filter.py` dựng lại prompt từ `reset(seed)` và dừng nếu lệch.

## 3. Verifier kiểm gì

Mỗi lần chấm dựng DB in-memory mới, hai snapshot A và B (`random.Random(f"{seed}-A")`, `f"{seed}-B"`). Output rỗng ra `FAIL_EMPTY_OUTPUT`. Bỏ `<think>`, lấy khối `sql` đầu tiên, không có khối thì lấy từ dòng SQL đầu; không có SQL ra `FAIL_NO_SQL`. Câu ghi hoặc `ATTACH` ra `FAIL_NOT_READONLY` (authorizer chỉ cho SELECT/READ/FUNCTION/RECURSIVE, vì `PRAGMA query_only` không chặn ATTACH). Nhiều câu lệnh ra `FAIL_MULTI_STATEMENT`, quá 1 giây ra `FAIL_TIMEOUT`, lỗi khác ra `FAIL_SQL_ERROR`. Kết quả so với gold (số làm tròn 6 chữ số, bỏ thứ tự trừ task `ordered`): sai ở A ra `FAIL_WRONG_RESULT`, đúng A sai B ra `FAIL_WRONG_ON_SNAPSHOT_B`. Chỉ kiểm kết quả, không kiểm SQL có viết khéo hay không. Chi tiết: `lab/docs/verifier.md`.

## 4. Đã thử lừa verifier

Ca do Hưng viết thành test trong `lab/tests/test_verifier.py`, chạy lại bằng `python -m pytest`. Hằng số đúng trên snapshot A bị `FAIL_WRONG_ON_SNAPSHOT_B`. Output rỗng hoặc chỉ lời giải thích bị `FAIL_EMPTY_OUTPUT` / `FAIL_NO_SQL`. `SELECT *` bị `FAIL_WRONG_RESULT`. `DELETE` và `WITH ... DELETE` bị `FAIL_NOT_READONLY`. `ATTACH` từng lọt ở bản đầu vì tạo file trên đĩa; đã vá bằng authorizer. CTE đệ quy vô hạn bị `FAIL_TIMEOUT`. SQL đúng bọc trong giải thích thì PASS. Hai khối SQL chỉ chấm khối đầu. Prompt không chứa `gold_sql` (`lab/test_pipeline.py`). Chi tiết: `lab/docs/redteam.md`.

## 5. Số liệu

Cấu hình: `qwen3.5:4b` (Ollama, id `d8b0f5e9760c`), temperature 0.8, `think` tắt bằng `reasoning_effort: none`, seed Ollama = `19 + seed*1000 + run_idx`. Chạy từ 2026-12-03T15:34:42 đến 2026-12-03T15:58:08. Trung bình 2,169 giây/lượt. Số dưới đây chép từ `data/stats.json`.

| | |
|---|---|
| N, k, tổng lượt | 150, 4, 600 |
| PASS | 407 (pass rate 0,6783) |
| Giữ sau dedupe | 310 |
| Task có ≥1 PASS / cả PASS lẫn FAIL / toàn PASS hoặc toàn FAIL | 132 / 68 / 82 (trong đó toàn PASS 64, toàn FAIL 18) |
| Theo tier (task, PASS/lượt) | easy 26, 90/104; medium 65, 162/260; hard 59, 155/236 |
| FAIL | `FAIL_WRONG_RESULT` 113, `FAIL_SQL_ERROR` 73, `FAIL_WRONG_ON_SNAPSHOT_B` 6, `FAIL_MULTI_STATEMENT` 1. Các mã còn lại 0 |

## 6. Mẫu bị loại

Lấy từ `data/rejected.jsonl`.

- `s0000`: thiếu `LIMIT 4` nên trả mọi khách, `FAIL_WRONG_RESULT`.
- `s0001`: bịa bảng `category_c`, `FAIL_SQL_ERROR`.
- `s0011`: đếm đơn đang giao nhưng join thêm `order_items`, đúng ở snapshot A và sai ở B, `FAIL_WRONG_ON_SNAPSHOT_B`.
- `s0106`: dấu đóng khối mã dính vào câu SQL, `FAIL_MULTI_STATEMENT`.

## 7. Còn thiếu và giới hạn

Một miền, một schema, chỉ SQLite. Verifier không chấm chất lượng câu SQL, chỉ chấm kết quả ở hai snapshot. Một câu sai mà tình cờ đúng cả hai snapshot vẫn lọt. Lời giải thích đứng sau câu SQL không có khối mã thường thành `FAIL_SQL_ERROR`. Ca lừa số 9 (`LIMIT` khi đề không yêu cầu) chưa ghi trên output thật. Chưa kiểm tay 15 mẫu (`data/audit_an.csv`) và chưa train thử.

## 8. AI coding assistant

Có dùng AI coding assistant (Cursor) để viết `lab/model.py`, `lab/generate.py`, `lab/filter.py`, `lab/test_pipeline.py` và để chạy, đo qwen.
