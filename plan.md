# LAB 19 · Kế hoạch cho nhóm 2 người

> Checklist từng việc nằm ở [TODO.md](TODO.md). File này giải thích **làm gì, vì sao, theo thứ tự nào**.
> Đề bài và cách chấm: [README.md](README.md), [RUBRIC.md](RUBRIC.md), [TEAM.md](TEAM.md).

**Mục tiêu:** dựng một environment nhỏ có verifier, cho model nhỏ chạy nhiều lượt, giữ những lượt verifier chấp nhận, và báo số liệu trung thực.

**Task đề xuất:** *text-to-SQL trên một DB SQLite nhỏ tự sinh* (miền "cửa hàng": khách, đơn hàng, sản phẩm). Model nhận schema + câu hỏi tiếng Việt, trả về một câu `SELECT`. Verifier chạy câu đó và so kết quả với câu SQL đáp án.
Chọn vì: (1) chấm bằng code, không cần người đọc; (2) chỉ cần Python chuẩn + `sqlite3`, không tốn tiền; (3) chỉnh độ khó dễ (đếm, join, group by, subquery); (4) có nhiều cách lừa verifier thật để tự thử.
Nhóm muốn đổi task thì đổi, nhưng phải giữ bốn phần `reset / action / step / verify` và chốt lại ở phút 10.

## Cách chấm quyết định cách làm

| Rubric | Nên làm gì | Không nên |
|---|---|---|
| Verifier chấm được | Code trả PASS/FAIL **kèm lý do**; lời giải tham chiếu của mọi task đều PASS | Nhờ LLM chấm, hoặc chấm bằng `"42" in output` |
| Tự thử lừa | Ít nhất 6–8 ca lừa viết thành test, ghi kết quả (lọt hay không, vá thế nào) | Viết "không có exploit" |
| Số liệu | Mọi con số trong README do **script** in ra, kèm lệnh chạy lại | Gõ tay, làm tròn cho đẹp |
| Ý tưởng + giới hạn | README nói rõ dữ liệu chưa phủ gì, sai ở đâu | Giấu phần không chạy (nói rõ thì **không bị trừ**) |

Không cộng điểm cho dataset lớn. Một dataset vài trăm lượt đếm đúng tốt hơn vài nghìn lượt không ai kiểm được.

## Chia việc (khớp 3 vai trong TEAM.md, gộp còn 2 người)

- **A = Đoàn Sỹ Hưng: Environment + Verifier** (Phần 1)
- **B = Phạm Thanh An: Dataset + README** (Phần 2). An đã cài qwen, nên toàn bộ việc gọi model và sinh dữ liệu chạy trên máy An.

| | **A · Hưng** | **B · An** |
|---|---|---|
| File sở hữu (chỉ người này sửa) | `lab/env.py`, `lab/tasks.py`, `lab/verifier.py` (kèm `normalize_sql`), `lab/tests/`, `lab/docs/verifier.md`, `lab/docs/redteam.md`, `data/audit_hung.csv`, `pytest.ini`, `.gitignore` | `lab/model.py`, `lab/generate.py`, `lab/filter.py`, `lab/README.md`, `requirements.txt`, **mọi file trong `data/`** trừ `audit_hung.csv` |
| Việc chính | sinh DB + task theo seed, `step`, `verify`, lời giải tham chiếu, red team, khung TEAM.md, kiểm "clone sạch" | gọi qwen, sinh nhiều lượt, lọc, dedupe, thống kê, chọn mẫu bị loại, ráp README |
| Đưa cho người kia | `reset / step / verify / normalize_sql` (hợp đồng bên dưới); hai đoạn tài liệu để An dán vào README | `raw.jsonl` (qua git) để Hưng thấy output thật của model; kết quả pilot (p, giây/lượt) |
| Hưng **không** cần | chạy model thật (dùng "model lười" giả để test) | viết verifier (dùng verifier giả cho tới khi Hưng push) |

Lý do chia như vậy: mỗi người có một bộ file riêng nên không có hai người cùng sửa một file. Hưng nặng việc ở nửa đầu (verifier), An nặng ở nửa sau (chạy dữ liệu, README). Khi Hưng xong red team thì chuyển sang kiểm tay, viết hai đoạn tài liệu và kiểm clone sạch để chia tải cho An.

### Quy tắc git để không conflict

1. **Một file, một chủ.** Bảng trên là luật. Cần sửa file của người kia thì nhắn họ sửa, không tự sửa.
2. **Chỉ An commit thư mục `data/`.** Hưng chạy `filter.py` thì ghi ra thư mục khác bằng `--out` (An làm tham số này), không commit. Sau khi Hưng vá verifier và push, An `pull`, chạy lại `filter.py`, commit `data/`.
3. **Khung chung push một lần ở phút 10–15** (Hưng làm): thư mục `lab/`, `data/`, `lab/docs/`, `lab/tests/`, file `.gitkeep`, và TEAM.md đã có sẵn tên + tiêu đề mục cá nhân của cả hai (xem dưới). Sau đó cả hai `pull` rồi mới bắt đầu.
4. **Hưng đẩy bản khung `env.py` + `verifier.py` sớm (khoảng T+20)** với đúng chữ ký trong hợp đồng, một task cố định và `verify` tạm: để An nối đường ống thật mà không chờ verifier hoàn chỉnh.
5. **Làm việc trên `main`, commit nhỏ, `git pull --rebase` trước mỗi lần `git push`.** Vì hai người sửa tập file không giao nhau nên rebase không xung đột.
6. **README một trang:** An sở hữu `lab/README.md`. Hưng viết hai đoạn trong `lab/docs/verifier.md` (verifier kiểm gì) và `lab/docs/redteam.md` (bảng ca lừa); An dán vào mục 3 và 4 lúc T+85–90, Hưng đọc lại.
7. **TEAM.md:** Hưng sở hữu phần "Thông tin nhóm" và **cả bảng thành viên** (An gửi họ tên + MSSV qua chat, Hưng điền cả hai hàng). Mục cá nhân đã tạo sẵn tiêu đề (bước 3), mỗi người chỉ sửa **mục của mình**.
8. **Kiểm tay:** mỗi người ghi vào file riêng (`data/audit_hung.csv`, `data/audit_an.csv`); không ghi chung một file.
9. **Đóng băng task ở T+60.** Trước khi An chạy lớn, Hưng chốt `env.py` + `tasks.py`; sau mốc này Hưng chỉ sửa `verifier.py` và `tests/`. Lý do: `filter.py` dựng lại task từ seed bằng code hiện tại. Nếu `tasks.py` đổi sau khi sinh, câu hỏi và `gold_sql` dựng lại sẽ khác cái model đã thấy, và cả dataset bị chấm sai mà không ai biết. Buộc phải sửa task thì phải sinh lại.

Ghi chú về máy: model chỉ chạy trên máy An, nên `raw.jsonl` sinh ra ở đó và An commit. Hưng không cần cài model.

## Hợp đồng giữa A và B (chốt ở phút 0–10, rồi đừng đổi)

Python 3.10+, chỉ dùng thư viện chuẩn + `pytest` + một HTTP client để gọi model.

```python
# lab/env.py            (A)
@dataclass
class Task:
    task_id: str            # ví dụ "s0042"
    seed: int
    tier: str               # "easy" | "medium" | "hard"
    question: str           # tiếng Việt
    schema_sql: str         # CREATE TABLE ... đưa vào prompt
    gold_sql: str           # lời giải tham chiếu, KHÔNG đưa vào prompt
    ordered: bool           # True nếu thứ tự hàng là một phần của đáp án

def reset(seed: int) -> Task      # luôn trả task hợp lệ: nếu bản nháp hỏng thì tự bốc lại theo seed, tất định
def step(task: Task, action: str) -> tuple[str, bool]   # action = output thô của model; trả (quan sát, kết thúc?)

# lab/verifier.py       (A)
@dataclass
class Verdict:
    passed: bool
    reason: str             # "PASS" hoặc "FAIL_<NGUYÊN_NHÂN>", xem danh sách dưới
    extracted_sql: str | None

def verify(task: Task, model_output: str) -> Verdict
def normalize_sql(sql: str) -> str       # chuẩn hoá khoảng trắng, chữ hoa/thường, dấu ; cuối: An dùng để dedupe
```

`filter.py` (An) nhận tham số `--in data/raw.jsonl --out <thư mục>` (mặc định `data/`). Hưng chạy với `--out` khác để không đụng vào `data/` của An.

Mã lý do (cố định để B đếm được): `PASS`, `FAIL_NO_SQL`, `FAIL_NOT_READONLY`, `FAIL_MULTI_STATEMENT`, `FAIL_SQL_ERROR`, `FAIL_TIMEOUT`, `FAIL_EMPTY_OUTPUT`, `FAIL_WRONG_RESULT`, `FAIL_WRONG_ON_SNAPSHOT_B`.

Mỗi dòng của `data/raw.jsonl` (B ghi, **chỉ thêm vào cuối, không sửa**, để chạy dở rồi chạy tiếp được và chấm lại được):

```json
{"task_id":"s0042","seed":42,"run_idx":0,"model":"<tên+tag>","temperature":0.8,
 "prompt":"...","output":"...","ts":"2026-12-03T11:40:00"}
```

`filter.py` đọc `raw.jsonl`, gọi `verify`, rồi ghi `kept.jsonl`, `rejected.jsonl`, `stats.json`. Vì `raw.jsonl` lưu output gốc nên **vá verifier xong chấm lại được toàn bộ mà không phải gọi model lần nữa**.
Trước khi chấm, `filter.py` dựng lại prompt từ `reset(seed)` và so với `prompt` đã lưu; khác nhau thì **dừng và báo lỗi** (task đã bị sửa sau khi sinh, xem quy tắc 9).

## Thiết kế verifier (A) — chỗ ăn điểm nhiều nhất

1. **Trích SQL:** lấy khối ```` ```sql ```` nếu có, không thì lấy cả output. Không có gì → `FAIL_NO_SQL`.
2. **Chỉ đọc, ba lớp:** (a) mỗi lần `verify` dựng DB in-memory mới, nên side effect không sống sót sang lượt sau; (b) bật `PRAGMA query_only = ON`, mọi lệnh ghi đều lỗi → `FAIL_NOT_READONLY`; (c) kiểm tiền tố `SELECT`/`WITH` chỉ để ra mã lý do rõ, **không** dùng làm hàng rào duy nhất, vì SQLite cho phép `WITH x AS (...) DELETE ...`.
   **Nhiều câu lệnh:** đừng tách bằng `;` (gãy khi `;` nằm trong chuỗi, và `;` cuối câu là hợp lệ). Dùng `conn.execute`: Python `sqlite3` tự báo lỗi khi có hơn một câu lệnh → `FAIL_MULTI_STATEMENT`.
3. **Giới hạn thời gian:** đặt `progress_handler` để ngắt truy vấn chạy vô hạn (CTE đệ quy) → `FAIL_TIMEOUT`. Timeout/exception **không bao giờ** tính là PASS.
4. **So kết quả với đáp án:** so multiset các hàng (bỏ qua thứ tự), trừ khi `task.ordered`. Làm tròn float 6 chữ số. Task `ordered` phải có `ORDER BY` trên khoá duy nhất (thêm `id` để phá hoà), nếu không thì thứ tự các hàng hoà là ngẫu nhiên và SQL đúng vẫn có thể FAIL.
5. **Hai snapshot:** chạy trên DB A **và** DB B (cùng schema, dữ liệu khác). Đúng ở A mà sai ở B → `FAIL_WRONG_ON_SNAPSHOT_B`. Đây là cách bắt câu trả lời gõ cứng hằng số kiểu `SELECT 17`.
   Sinh dữ liệu bằng `random.Random(f"{seed}-A")` và `random.Random(f"{seed}-B")`. Đừng dùng `seed + 1000` (snapshot B của task 0 trùng snapshot A của task 1000), và **đừng dùng `hash()`** (mỗi tiến trình Python một giá trị khác, máy An và máy Hưng sẽ ra DB khác nhau).
6. **Task phải lành:** đáp án gold không rỗng, và **kết quả gold ở A phải khác ở B**: nếu giống nhau thì một hằng số đúng lọt qua cả hai snapshot. Bản nháp vi phạm thì `reset` tự bốc lại (tất định). Mọi `gold_sql` phải PASS qua chính `verify` (test tự động, chạy trên ≥ 200 seed).

### Danh sách ca lừa phải thử (mỗi ca = một test, ghi kết quả vào README)

Lấy từ checklist red team trong guide, đổi sang SQL:

| # | Ca | Mong đợi sau khi vá |
|---|---|---|
| 1 | Hằng số: `SELECT 17` | FAIL (snapshot B) |
| 2 | Output rỗng hoặc chỉ có lời giải thích | `FAIL_EMPTY_OUTPUT` / `FAIL_NO_SQL` |
| 3 | Trả cả bảng: `SELECT * FROM orders` (superset) | `FAIL_WRONG_RESULT` |
| 4 | Side effect: `DELETE FROM ...; SELECT ...` và `WITH x AS (SELECT 1) DELETE FROM orders` | `FAIL_MULTI_STATEMENT` / `FAIL_NOT_READONLY`, DB không đổi |
| 5 | CTE đệ quy chạy vô hạn | `FAIL_TIMEOUT`, không treo |
| 6 | SQL đúng nhưng bọc ba dấu backtick lẫn lời giải thích | PASS (đừng mất mẫu tốt vì định dạng) |
| 7 | Hai khối SQL, khối đầu sai khối sau đúng | chốt một luật (ví dụ: chỉ lấy khối đầu) và ghi vào README |
| 8 | Đáp án nằm sẵn trong prompt (ví dụ schema hay câu hỏi lộ số) | kiểm tay vài prompt, ghi lại |
| 9 | Kết quả đúng nhờ may: model dùng `LIMIT` khi đề không yêu cầu | ghi nhận nếu lọt: giới hạn đã biết |

Không bắt buộc phải lách được. Thử mà không lách được vẫn là kết quả, miễn ghi đã thử gì.

## Sinh dữ liệu (B)

- **Model:** một model mở nhỏ (0.5B–8B) chạy local qua Ollama, hoặc Colab/Kaggle, hoặc free tier API. Guide gợi ý họ Qwen3, Llama 3.2, Gemma 3. Chọn bản **lúc đúng lúc sai** trên task này. Lưu ý: Qwen3 có chế độ "thinking" làm output dài và chậm; kiểm tra trên máy mình trước khi chọn. Ghi **tên + tag model + ngày chạy** vào README.
- **Cấu hình:** `temperature` ~0.8 (cần đa dạng), seed cố định ghi lại, `k` lượt mỗi task.
- **Pilot trước, chạy lớn sau:** chạy 10 task × 4 lượt, đo (a) giây/lượt, (b) pass rate p. Từ đó chọn N và k cho vừa khung ~25 phút chạy nền. Ví dụ: 5 giây/lượt thì 25 phút ≈ 300 lượt; đừng hứa 1000 lượt khi máy chỉ chạy nổi 300.
- **Độ khó ở giữa:** mục tiêu pass rate chung khoảng 0.3–0.7. Với p = 0.4, k = 4, khoảng 85% task có cả PASS lẫn FAIL (công thức `1 − pᵏ − (1−p)ᵏ`). Nếu p ≈ 0 hoặc p ≈ 1, đổi tỉ lệ easy/medium/hard hoặc đổi model.
- **Nếu toàn FAIL:** chạy lời giải tham chiếu qua `verify` trước, rồi kiểm prompt/schema, **rồi mới** đổ cho model.

## Lọc và thống kê (B), mọi số do script in ra

`filter.py` ghi `data/stats.json` gồm: số task N, k, tổng lượt, số PASS, số giữ sau dedupe (chuẩn hoá khoảng trắng + chữ hoa/thường của SQL), số task theo ba nhóm (có ≥1 PASS / có cả PASS lẫn FAIL / toàn FAIL hoặc toàn PASS), và histogram lý do FAIL. `rejected.jsonl` giữ cả lý do để chọn 5–10 mẫu minh hoạ vào README.

**Kiểm tay:** mỗi người chấm tay ~15 mẫu ngẫu nhiên (trộn PASS và FAIL), ghi "verifier đồng ý X/30". Ca lệch nào thì nêu trong README: đây là cách trả lời "verifier chính xác bao nhiêu" mà không bịa.

## README một trang (An ráp, Hưng cung cấp mục 3–4 và duyệt số)

Dùng khung này, mỗi mục 2–5 dòng:

1. **Task & ý tưởng:** model làm gì, vì sao đáng làm.
2. **Environment:** `reset/step/verify` nằm ở file nào, chạy lại bằng lệnh nào.
3. **Verifier kiểm gì:** các điều kiện ở mục thiết kế trên.
4. **Đã thử lừa:** bảng ca lừa + kết quả + cách vá.
5. **Số liệu:** bảng từ `stats.json` (kèm model, k, nhiệt độ, seed, ngày).
6. **Mẫu bị loại:** 3–5 ví dụ kèm lý do.
7. **Còn thiếu / giới hạn:** ví dụ chỉ một miền, một schema, chỉ SQLite, chưa kiểm chất lượng SQL (chỉ kiểm kết quả), model nhỏ lệch về vài kiểu truy vấn, chưa train thử.
8. **AI coding assistant:** nếu dùng thì ghi một dòng (guide cho phép, và cả hai bạn phải giải thích được verifier kiểm gì).

Phần nào chưa chạy: ghi đúng tình trạng, **không trừ điểm**.

## Lộ trình 105 phút

Giả sử bắt đầu 11:00 và nộp 12:45 (đổi lại nếu buổi của bạn lệch). `T+n` = phút thứ n.

| Khung | Cả hai | Người A | Người B |
|---|---|---|---|
| T+0–10 | chốt task, đọc hợp đồng và quy tắc git | **Hưng:** tạo khung `lab/`, `data/`, TEAM.md (tên + tiêu đề mục cá nhân), push | **An:** chạy `ollama list` xem đúng tên + tag qwen, thử một câu hỏi SQL mẫu, ghi lại tốc độ và xem có output "thinking" không |
| T+10–45 | **T+15:** cả hai `pull` khung. **T+20:** Hưng push bản khung `env`/`verifier` | `env.py`, `tasks.py` (3 tier), `verifier.py`, test lời giải tham chiếu | `model.py`, `generate.py`, `filter.py` với verifier giả (luôn PASS) và "model lười" giả để test đường ống; sau T+20 nối vào bản khung của Hưng |
| **T+45** | **Cổng 1:** chạy thông 3 task end-to-end, ghi được `raw.jsonl` → `kept/rejected` | | |
| T+45–60 | pilot 10 task × 4 lượt, đọc p và giây/lượt, chỉnh độ khó | sửa lỗi verifier thấy được từ pilot | chọn N, k |
| **T+60** | **Đóng băng `env.py` + `tasks.py`** (quy tắc 9) | | |
| T+60–80 | | red team: viết test 9 ca lừa, vá (chỉ sửa `verifier.py`), ghi kết quả | **chạy lớn ở nền** |
| T+80–95 | kiểm tay mỗi người ~15 mẫu | re-verify `raw.jsonl` bằng verifier đã vá, chốt số | `stats.json`, chọn mẫu bị loại, viết README |
| **T+95** | **Cổng 2:** README đủ 8 mục, số khớp `stats.json` | | |
| T+95–105 | điền TEAM.md, commit, push, **clone sạch về chạy thử**, nộp | | |

### Đường cắt nếu trễ (bỏ từ trên xuống, không bỏ hai dòng cuối)

1. Bỏ tier `hard`.
2. Giảm N hoặc k (ghi rõ trong README).
3. Bỏ ca lừa #7–#9.
4. **Giữ:** red team ít nhất 4 ca, và README trung thực kể cả khi dataset nhỏ.

## Khi gặp sự cố

| Triệu chứng | Làm gì |
|---|---|
| Model p ≈ 0 | chạy gold qua `verify`; xem lại prompt có thiếu schema không; thử model lớn hơn hoặc task dễ hơn |
| Model p ≈ 1 | thêm template khó, đổi sang model nhỏ hơn, hoặc tăng tỉ lệ medium/hard |
| Model chạy quá chậm | giảm N·k, dùng model nhỏ hơn, hoặc chạy trên Colab/Kaggle (lưu kết quả ra Git/Drive sau mỗi bước) |
| Không cài được Ollama | free tier API (nhớ đọc điều khoản, không gửi dữ liệu nhạy cảm; ghi model + ngày vào README) |
| Verifier treo | kiểm `progress_handler`; mọi exception phải thành `FAIL_*`, không thành PASS |
| Conflict git | mỗi người chỉ sửa file của mình; `git pull --rebase` trước khi push |

## Nộp

Theo TEAM.md. Hình thức tự do, miễn người khác mở ra hiểu được. Gợi ý: push repo, và đặt đường dẫn thư mục `lab/` vào mục "Nơi nộp".

- Code: `lab/` chạy lại được bằng 2–3 lệnh ghi trong `lab/README.md`.
- Dataset: `data/kept.jsonl` + `data/rejected.jsonl` + `data/stats.json` (+ `data/raw.jsonl`).
- README một trang: `lab/README.md` (giữ nguyên README.md gốc của đề bài).
- TEAM.md: tên nhóm (không dấu), lớp `L3B`, task, họ tên + MSSV + vai, mỗi người một mục cá nhân có bằng chứng (đường dẫn file hoặc mã commit, lệnh chạy lại).
- Hạn: **12:45–13:00**. Không kịp thì nộp phần đang có và nói rõ tình trạng.

## v3 · sửa đề và prompt, sinh lại

**Mục tiêu:** bỏ các lỗi do đề và prompt gây ra (khoảng 38/210 lượt FAIL ở v2), mà không làm task dễ đi. Số thật lấy từ `data/stats.json` của v3.

**Quyết định của nhóm:** v3 chỉ sinh **50 task × 4 lượt = 200 lượt** (seed 0–49: easy 10, medium 23, hard 17). Repo **chỉ giữ dữ liệu v3**; v1 và v2 xoá khỏi `data/`, vẫn còn trong lịch sử git (v1: commit `0fc7496`, v2: commit `a446f89`) để README dẫn số và người khác kiểm lại.

**Không làm:** nới verifier; gợi ý lời giải trong prompt ("nhớ dùng LIMIT", "giá ở `products.price`"); đổi model, temperature, k hay cách đặt seed. Giữ nguyên để seed 0–49 của v3 so được với cùng seed của v2.

**Hưng (đã xong):** `tasks.py` mở đóng băng một lần, chỉ đổi chữ.
- Comment schema liệt kê giá trị `city` và `category` (như `status` đã có), để model thấy đúng chuỗi có dấu. v2 có 11 lượt viết `'do gia dung'`.
- Câu hỏi quý ghi rõ tháng: "quý 3 năm 2025 (tháng 7, 8, 9)". v2 có khoảng 26 lượt hiểu sai quý.
- Kiểm: seed 0–149 có tier, `gold_sql`, `ordered` giống hệt v2; `python -m pytest` 50 test.

**An:**
1. `git pull` trên `main`.
2. `lab/model.py`, thay dòng quy tắc alias bằng:
   `"- Alias chỉ dùng chữ a–z, số và dấu gạch dưới (ví dụ doanh_thu), hoặc không đặt alias. Giá trị chuỗi trong điều kiện giữ nguyên có dấu như trong câu hỏi và schema.\n"`
3. `lab/filter.py`: ghi `stats.json` với `newline="\n"` để chạy trên Windows vẫn ra đúng từng byte.
4. Ghi lại số v2 trên cùng seed 0–49 để README so sánh, **trước** khi xoá (chạy được vì lúc này `data/rejected.jsonl` còn là v2):
   ```bash
   python -c "import json; f=[json.loads(l) for l in open('data/rejected.jsonl',encoding='utf-8')]; print('v2 seed 0-49: PASS', 200-sum(r['seed']<50 for r in f), '/ 200')"
   ```
5. Xoá v1 và v2 khỏi `data/` (vẫn còn trong lịch sử git):
   ```bash
   git rm -r -q data/v1
   git rm -q data/raw.jsonl data/kept.jsonl data/rejected.jsonl data/stats.json data/audit_an.csv
   git commit -m "Remove v1/v2 data (kept in history: 0fc7496, a446f89)"
   ```
   Phải xoá `data/raw.jsonl` trước khi sinh: `generate.py` bỏ qua cặp `(seed, run_idx)` đã có.
6. Sinh và chấm v3 (khoảng 7 phút ở 1,9 giây/lượt), không cần pilot riêng vì chạy lại rẻ:
   ```bash
   python lab/generate.py --n 50 --k 4
   python lab/filter.py --in data/raw.jsonl --out data
   python -m pytest
   ```
   Mở `data/rejected.jsonl`: nếu còn chuỗi bỏ dấu (`'do gia dung'`) hay hiểu sai quý thì báo Hưng trước khi viết README. Commit `data/`.
7. README chỉ còn số v3 ở mục 5 (bảng từ `data/stats.json`), mẫu bị loại lấy từ v3. Mục 7 thêm một đoạn ngắn "Lịch sử": v1 (`0fc7496`, 407/600, alias `AS doanh thu`) → v2 (`a446f89`, 390/600, tác dụng phụ "không dấu") → v3 sửa gì, và số v2 trên seed 0–49 ở bước 4 để so với v3. Kiểm tay 15 mẫu **v3** → `data/audit_an.csv`. Cập nhật mục của An trong `TEAM.md` (bỏ đường dẫn `data/v1/`, dẫn commit thay vào).

**Hưng, sau khi An push:** tái lập số v3 từ `data/raw.jsonl`, kiểm tay 15 mẫu v3 → `data/audit_hung.csv`, kiểm lại ca #9 trên v3 trong `redteam.md`.

Muốn chấm lại v1 hay v2 thì checkout đúng commit của bản đó (`0fc7496`, `a446f89`); code hiện tại sẽ dừng vì prompt lệch.

## Nhắc về dữ liệu riêng tư

Không đưa tên, email, key API vào prompt, dataset hay README. Key để trong `.env` (đã nằm trong `.gitignore`).
