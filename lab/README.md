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

Sau lọc, `kept.jsonl` chứa mẫu PASS không trùng; `rejected.jsonl` chứa mẫu FAIL với mã verifier trong `reason`; `duplicates.jsonl` chứa mẫu PASS bị loại vì trùng SQL sau chuẩn hóa trong cùng task, với `filter_reason: DUPLICATE_SQL` và `duplicate_of` chỉ tới mẫu được giữ. Lý do trùng là bước lọc, không phải kết luận FAIL của verifier.

## 3. Verifier kiểm gì

Mỗi lần chấm dựng DB in-memory mới. A và B là hai snapshot ngẫu nhiên tất định; C = B cộng một khách chưa có đơn ở mỗi thành phố. C chỉ dùng để chấm, không đổi prompt hay gold. Verifier bỏ thinking, lấy khối SQL đầu tiên (hoặc từ dòng SQL đầu, bỏ fence mồ côi), chặn ghi/ATTACH bằng `query_only` và authorizer, giới hạn 1 giây mỗi snapshot. So kết quả theo multiset, số làm tròn 6 chữ số; chỉ giữ thứ tự hàng khi task yêu cầu, không so tên cột. Sai ở A → `FAIL_WRONG_RESULT`; đúng A sai B → `FAIL_WRONG_ON_SNAPSHOT_B`; đúng A/B sai C → `FAIL_WRONG_ON_EDGE_CASES`. Các mã khác: `FAIL_EMPTY_OUTPUT`, `FAIL_NO_SQL`, `FAIL_NOT_READONLY`, `FAIL_MULTI_STATEMENT`, `FAIL_TIMEOUT`, `FAIL_SQL_ERROR`. Chi tiết: [verifier](docs/verifier.md).

## 4. Đã thử lừa verifier

Test của Hưng kiểm hằng số gõ cứng (bị bắt ở B), output rỗng, chỉ giải thích, `SELECT *`, DELETE kể cả trong WITH, nhiều câu lệnh, CTE vô hạn và hai khối SQL. ATTACH từng tạo file thật ở bản đầu, đã vá bằng authorizer. SQL đúng trong fence vẫn PASS; fence mồ côi đã được xử lý. Trên dữ liệu thật v3, JOIN thay LEFT JOIN từng lọt ở `s0008` lượt 2 và `s0026` lượt 2, 3; snapshot C nay loại cả ba. Không thấy lượt PASS có LIMIT khi gold không có. Test pipeline kiểm prompt không chứa gold. Chi tiết và kết quả từng ca: [red team](docs/redteam.md).

## 5. Số liệu

v3: `qwen3.5:4b` (Ollama, id `d8b0f5e9760c`), temperature 0.8, `reasoning_effort: none`, seed Ollama = `19 + seed*1000 + run_idx`, N = 50, k = 4. Thời gian 2026-12-03T17:23:35–17:30:00; trung bình 2,004 giây/lượt.

| Chỉ số | v3 |
|---|---:|
| PASS / lượt | 142/200 (71%) |
| Giữ sau dedupe | 115 |
| FAIL verifier / PASS bị loại do trùng | 58 / 27 |
| Task có ít nhất một PASS | 47 |
| Task có cả PASS lẫn FAIL | 28 |
| Task toàn PASS hoặc toàn FAIL | 22 (19 toàn PASS, 3 toàn FAIL) |

Theo tier (task, PASS/lượt): easy 10, 38/40; medium 23, 61/92; hard 17, 43/68. Lý do FAIL: `FAIL_SQL_ERROR` 21, `FAIL_WRONG_RESULT` 32, `FAIL_WRONG_ON_SNAPSHOT_B` 2, `FAIL_WRONG_ON_EDGE_CASES` 3; các mã FAIL khác đều 0. Kiểm tra theo danh sách chuỗi không dấu trong hướng dẫn v3: 0 lượt FAIL có lỗi bỏ dấu được dò thấy; 15 lượt câu quý FAIL, không lượt nào dùng `%q`.

Thống kê tất cả lý do loại (`filter_rejection_histogram` trong `stats.json`):

| Lý do | Ý nghĩa | Lượt |
|---|---|---:|
| `FAIL_NO_SQL` | Không trích được SQL | 0 |
| `FAIL_NOT_READONLY` | Lệnh không được phép | 0 |
| `FAIL_MULTI_STATEMENT` | Nhiều câu lệnh | 0 |
| `FAIL_SQL_ERROR` | SQL lỗi khi thực thi | 21 |
| `FAIL_TIMEOUT` | Vượt thời gian thực thi | 0 |
| `FAIL_EMPTY_OUTPUT` | Output rỗng | 0 |
| `FAIL_WRONG_RESULT` | Sai kết quả trên A | 32 |
| `FAIL_WRONG_ON_SNAPSHOT_B` | Đúng A, sai B | 2 |
| `FAIL_WRONG_ON_EDGE_CASES` | Đúng A/B, sai C | 3 |
| `DUPLICATE_SQL` | PASS nhưng trùng SQL đã chuẩn hóa trong cùng task | 27 |
| **Tổng bị loại** | | **85** |

Các dòng FAIL được lưu trong `data/rejected.jsonl`; các lượt trùng nằm trong `data/duplicates.jsonl`. Như vậy 115 giữ + 85 loại = 200 lượt.

## 6. Mẫu bị loại

Lấy từ `data/rejected.jsonl` của v3:

- `s0029`, lượt 3: thiếu ngoặc `AND`/`OR` nên điều kiện «hoàn thành» không áp dụng cho tháng 11 và 12, `FAIL_WRONG_RESULT`.
- `s0012`, lượt 1: thiếu `LIMIT 4`, `FAIL_WRONG_RESULT`.
- `s0014`, lượt 3: dùng `order_items.price` dù giá nằm ở `products`, `FAIL_SQL_ERROR`.
- `s0026`, lượt 3: dùng JOIN thường, bỏ khách chưa có đơn; đúng A/B nhưng sai C, `FAIL_WRONG_ON_EDGE_CASES`.

## 7. Còn thiếu và giới hạn

Một miền, một schema, chỉ SQLite. Verifier so kết quả trên A/B/C; C vá riêng ca khách chưa có đơn. Câu SQL sai vẫn có thể tình cờ đúng trên cả ba; chưa có ca biên cho sản phẩm chưa bán hoặc tháng không có đơn. Chưa train thử.

Lịch sử: v1 (commit `0fc7496`, 150 × 4) có 407/600 PASS và 42 lượt lỗi do alias có khoảng trắng (`AS doanh thu`). v2 (commit `a446f89`) cấm alias có khoảng trắng, đạt 390/600 PASS; câu «alias không dấu» có tác dụng phụ là model bỏ dấu cả giá trị chuỗi (11 lượt, v1 có 2). v3 yêu cầu giữ dấu giá trị, liệt kê giá trị hợp lệ trong schema và ghi rõ tháng của quý. Trên cùng seed 0–49: v2 125/200, v3 ban đầu 145/200. Sau bản vá verifier `f557afb`, chấm lại chính raw v3: 142/200 PASS, giữ 115 thay vì 118; ba lượt JOIN sai bị loại, không sinh lại. Số v2 là kết quả lịch sử với verifier cũ, không phải so sánh dưới cùng verifier mới. Muốn chấm lại v1 hoặc v2 cần checkout đúng commit tương ứng.

Tỉ lệ tier của 50 task là easy 10, medium 23, hard 17 (20/46/34%) so với 30/40/30 đặt trong `TIER_WEIGHTS`, vì `reset` bốc lại các task mà đáp án ở hai snapshot trùng nhau (hay gặp ở câu đếm).

Giữ nguyên 15 mẫu audit ban đầu để đối chiếu trước/sau bản vá. Ban đầu có 8 PASS/7 FAIL, AI đồng ý verifier 14/15; nay có 7 PASS/8 FAIL, AI đồng ý 15/15 vì `s0026` lượt 3 đã bị loại đúng. Cột `human_agrees` do AI điền theo yêu cầu của An; chưa phải kiểm tay độc lập của người. Chi tiết ở `data/audit_an.csv`, kết quả SQL trên A/B/C ở `data/kiem_tay_15_mau.txt`.

Lệnh chọn lại đúng tập ban đầu từ dữ liệu trước bản vá (không dùng kept/rejected mới vì tập đó đã đổi):

```bash
python -c "import json,random,subprocess; read=lambda p:[json.loads(l) for l in subprocess.check_output(['git','show','7e37650:'+p]).decode('utf-8').splitlines()]; g=random.Random(19); [print(x['task_id'],x['seed'],x['run_idx'],x['tier'],x['reason'],sep=',') for x in g.sample(read('data/kept.jsonl'),8)+g.sample(read('data/rejected.jsonl'),7)]"
```

**Audit tay của Hưng:** 15 mẫu khác (8 PASS, 7 FAIL, không trùng tập trên) chọn trên data đã chấm lại với snapshot C. Hưng tự đọc từng câu SQL: **đồng ý verifier 15/15**; chi tiết trong `data/audit_hung.csv`. Trong đó `s0008` lượt 2 (RIGHT JOIN bỏ khách chưa có đơn) bị snapshot C bắt đúng. Giới hạn: 15 mẫu không có ca `FAIL_WRONG_ON_SNAPSHOT_B`. Lệnh chọn lại đúng 15 mẫu:

```bash
python -c "import csv,json,random; L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]; a={(r['task_id'],int(r['run_idx'])) for r in csv.DictReader(open('data/audit_an.csv',encoding='utf-8'))}; f=lambda rs:[r for r in rs if (r['task_id'],int(r['run_idx'])) not in a]; g=random.Random(2603990); [print(x['task_id'],x['seed'],x['run_idx'],sep=',') for x in g.sample(f(L('data/kept.jsonl')),8)+g.sample(f(L('data/rejected.jsonl')),7)]"
```

## 8. AI coding assistant

Có dùng AI coding assistant (Cursor) để viết `lab/model.py`, `lab/generate.py`, `lab/filter.py`, `lab/test_pipeline.py` và để chạy, đo qwen. Codex hỗ trợ v3, chấm lại sau bản vá snapshot C, cập nhật tài liệu và đánh giá audit.
