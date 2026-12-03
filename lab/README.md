# LAB 19 · Text-to-SQL trên SQLite: environment, verifier, dataset

<!-- Chủ file: Phạm Thanh An. Số ở mục 5 chép từ data/stats.json sau filter. -->

## 1. Task và ý tưởng

Model nhỏ nhận schema cửa hàng (khách, sản phẩm, đơn, dòng đơn) và một câu hỏi tiếng Việt, trả về một câu `SELECT` cho SQLite. Việc này đáng làm vì chấm được bằng code, không tốn API, và độ khó chỉnh được bằng đếm, join, group by, subquery.

## 2. Environment và cách chạy lại

`reset(seed)` và `step` nằm ở `lab/env.py` (task ở `lab/tasks.py`). `verify` và `normalize_sql` nằm ở `lab/verifier.py`. Model, prompt và lần gọi Ollama nằm ở `lab/model.py`.

```text
python lab/generate.py --n 50 --k 4
python lab/filter.py --in data/raw.jsonl --out data
python -m pytest
```

`generate.py` chỉ thêm cuối `data/raw.jsonl`; chạy lại cùng lệnh thì bỏ qua lượt đã có. Muốn sinh mới, dùng `--out` với đường dẫn mới. `filter.py` dựng lại prompt từ `reset(seed)` và dừng nếu lệch. Trên Windows, nếu console không dùng UTF-8, đặt `$env:PYTHONIOENCODING = 'utf-8'` trong PowerShell trước khi chạy để tránh lỗi in thông báo.

## 3. Verifier kiểm gì

Mỗi lần chấm dựng DB in-memory mới, hai snapshot A và B (`random.Random(f"{seed}-A")`, `f"{seed}-B"`). Output rỗng ra `FAIL_EMPTY_OUTPUT`. Bỏ `<think>`, lấy khối `sql` đầu tiên, không có khối thì lấy từ dòng SQL đầu; không có SQL ra `FAIL_NO_SQL`. Câu ghi hoặc `ATTACH` ra `FAIL_NOT_READONLY` (authorizer chỉ cho SELECT/READ/FUNCTION/RECURSIVE, vì `PRAGMA query_only` không chặn ATTACH). Nhiều câu lệnh ra `FAIL_MULTI_STATEMENT`, quá 1 giây ra `FAIL_TIMEOUT`, lỗi khác ra `FAIL_SQL_ERROR`. Kết quả so với gold (số làm tròn 6 chữ số, bỏ thứ tự trừ task `ordered`): sai ở A ra `FAIL_WRONG_RESULT`, đúng A sai B ra `FAIL_WRONG_ON_SNAPSHOT_B`. Chỉ kiểm kết quả, không kiểm SQL có viết khéo hay không. Chi tiết: `lab/docs/verifier.md`.

## 4. Đã thử lừa verifier

Ca do Hưng viết thành test trong `lab/tests/test_verifier.py`, chạy lại bằng `python -m pytest`. Hằng số đúng trên snapshot A bị `FAIL_WRONG_ON_SNAPSHOT_B`. Output rỗng hoặc chỉ lời giải thích bị `FAIL_EMPTY_OUTPUT` / `FAIL_NO_SQL`. `SELECT *` bị `FAIL_WRONG_RESULT`. `DELETE` và `WITH ... DELETE` bị `FAIL_NOT_READONLY`. `ATTACH` từng lọt ở bản đầu vì tạo file trên đĩa; đã vá bằng authorizer. CTE đệ quy vô hạn bị `FAIL_TIMEOUT`. SQL đúng bọc trong giải thích thì PASS. Hai khối SQL chỉ chấm khối đầu. Prompt không chứa `gold_sql` (`lab/test_pipeline.py`). Chi tiết: `lab/docs/redteam.md`.

## 5. Số liệu

v3: `qwen3.5:4b` (Ollama, id `d8b0f5e9760c`), temperature 0.8, `reasoning_effort: none`, seed Ollama = `19 + seed*1000 + run_idx`, N = 50, k = 4. Thời gian 2026-12-03T17:23:35–17:30:00; trung bình 2,004 giây/lượt.

| Chỉ số | v3 |
|---|---:|
| PASS / lượt | 145/200 (72,5%) |
| Giữ sau dedupe | 118 |
| Task có ít nhất một PASS | 47 |
| Task có cả PASS lẫn FAIL | 27 |
| Task toàn PASS hoặc toàn FAIL | 23 (20 toàn PASS, 3 toàn FAIL) |

Theo tier (task, PASS/lượt): easy 10, 38/40; medium 23, 64/92; hard 17, 43/68. Lý do FAIL: `FAIL_SQL_ERROR` 21, `FAIL_WRONG_RESULT` 32, `FAIL_WRONG_ON_SNAPSHOT_B` 2; các mã FAIL khác đều 0. Kiểm tra theo danh sách chuỗi không dấu trong hướng dẫn v3: 0 lượt FAIL có lỗi bỏ dấu được dò thấy; 15 lượt câu quý FAIL, không lượt nào dùng `%q`.

## 6. Mẫu bị loại

Lấy từ `data/rejected.jsonl` của v3:

- `s0029`, lượt 3: thiếu ngoặc `AND`/`OR` nên điều kiện «hoàn thành» không áp dụng cho tháng 11 và 12, `FAIL_WRONG_RESULT`.
- `s0012`, lượt 1: thiếu `LIMIT 4`, `FAIL_WRONG_RESULT`.
- `s0014`, lượt 3: dùng `order_items.price` dù giá nằm ở `products`, `FAIL_SQL_ERROR`.
- `s0035`, lượt 0: dùng `o.status` mà không join `orders`, `FAIL_SQL_ERROR`.

## 7. Còn thiếu và giới hạn

Một miền, một schema, chỉ SQLite. Verifier chỉ so kết quả trên hai snapshot nên câu sai vẫn có thể lọt: `s0026`, lượt 3 dùng `JOIN` thường, bỏ khách chưa có đơn, nhưng PASS trên cả hai snapshot. Chưa train thử.

Lịch sử: v1 (commit `0fc7496`, 150 × 4) có 407/600 PASS và 42 lượt lỗi do alias có khoảng trắng (`AS doanh thu`). v2 (commit `a446f89`) cấm alias có khoảng trắng, đạt 390/600 PASS; câu «alias không dấu» có tác dụng phụ là model bỏ dấu cả giá trị chuỗi (11 lượt, v1 có 2). v3 yêu cầu giữ dấu giá trị, liệt kê giá trị hợp lệ trong schema và ghi rõ tháng của quý. Trên cùng seed 0–49: v2 125/200, v3 145/200. Muốn chấm lại v1 hoặc v2 cần checkout đúng commit tương ứng.

Tỉ lệ tier của 50 task là easy 10, medium 23, hard 17 (20/46/34%) so với 30/40/30 đặt trong `TIER_WEIGHTS`, vì `reset` bốc lại các task mà đáp án ở hai snapshot trùng nhau (hay gặp ở câu đếm).

Đã chọn 15 mẫu v3 (8 PASS, 7 FAIL) bằng lệnh dưới đây. AI đã đọc và đối chiếu từng câu SQL: đồng ý verifier 14/15, bất đồng ở `s0026` lượt 3; chi tiết trong `data/audit_an.csv`. Cột `human_agrees` để trống vì An chưa kiểm tay; cần người kiểm lại trước khi xem đây là audit của người.

```bash
python -c "import json,random; k=[json.loads(l) for l in open('data/kept.jsonl',encoding='utf-8')]; j=[json.loads(l) for l in open('data/rejected.jsonl',encoding='utf-8')]; g=random.Random(19); [print(x['task_id'],x['seed'],x['run_idx'],x['tier'],x['reason'],sep=',') for x in g.sample(k,8)+g.sample(j,7)]"
```

## 8. AI coding assistant

Có dùng AI coding assistant (Cursor) để viết `lab/model.py`, `lab/generate.py`, `lab/filter.py`, `lab/test_pipeline.py` và để chạy, đo qwen.
