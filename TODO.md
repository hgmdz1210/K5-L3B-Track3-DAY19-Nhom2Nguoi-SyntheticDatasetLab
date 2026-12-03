# TODO · LAB 19 (Đoàn Sỹ Hưng + Phạm Thanh An)

Giải thích chi tiết và hợp đồng giữa hai người ở [plan.md](plan.md). Tick `[x]` khi xong. Giả sử bắt đầu 11:00, nộp 12:45 (`T+n` = phút thứ n).

- **Hưng (A):** Environment + Verifier. File: `lab/env.py`, `lab/tasks.py`, `lab/verifier.py`, `lab/tests/`, `lab/docs/`, `data/audit_hung.csv`
- **An (B):** Dataset + README. File: `lab/model.py`, `lab/generate.py`, `lab/filter.py`, `lab/README.md`, mọi file trong `data/` (trừ `audit_hung.csv`). Model qwen chạy trên máy An.

**Luật chung:** mỗi file một chủ, không sửa file người kia. `git pull --rebase` trước mỗi `git push`. Chỉ An commit `data/`.

## Cập nhật sau v3 · An

- [x] Chấm lại 200 lượt raw v3 với verifier `f557afb` (snapshot C): 142 PASS, giữ 115, ba lượt `FAIL_WRONG_ON_EDGE_CASES`; không sinh lại.
- [x] Cập nhật README mục 3–7, số liệu và mục cá nhân của An trong TEAM; 57 test pass.
- [x] Đối chiếu lại cùng 15 mẫu audit bằng AI: đồng ý verifier 15/15 sau bản vá; lưu kết quả SQL trên A/B/C trong `data/kiem_tay_15_mau.txt`.
- [ ] An kiểm lại độc lập các đánh giá AI trong audit; gửi MSSV cho Hưng.
- [x] Commit và push kết quả chấm lại lên nhánh `PhamThanhAn` (xem lịch sử Git của nhánh).

Các checkbox lịch trình bên dưới được giữ lại nếu chưa có bằng chứng về bước phối hợp hoặc chạy pilot tương ứng.

## T+0–15 · Khởi động

**Cả hai**
- [ ] Đọc plan.md: hợp đồng + quy tắc git
- [ ] Chốt task (đề xuất text-to-SQL trên SQLite, miền cửa hàng). Đổi task thì phải còn đủ `reset / step / verify`

**Hưng**
- [ ] Tạo khung `lab/` (`env.py`, `tasks.py`, `verifier.py`, `model.py`, `generate.py`, `filter.py`, `tests/`, `docs/`) và `data/` (kèm `.gitkeep`)
- [ ] TEAM.md: điền tên nhóm, lớp `L3B`, nơi nộp; điền tên + vai cả hai vào bảng; **tạo sẵn hai tiêu đề mục cá nhân** (`## DoanSyHung-<MSSV>` và `## PhamThanhAn-<MSSV>`) để sau này không sửa chung một chỗ
- [ ] Push khung. Nhắn An `pull`

**An**
- [ ] `ollama list`: ghi lại đúng tên + tag qwen đang có
- [ ] Gọi thử qwen với một câu hỏi SQL mẫu: đo giây/lượt, xem có sinh phần "thinking" dài không, xem trả lời có kèm giải thích không
- [ ] `git pull` khung của Hưng (khi Hưng báo)

## Hưng · Environment + Verifier

**T+15–45**
- [ ] **T+20: push bản khung** `env.py` + `verifier.py` đúng chữ ký trong plan.md (một task cố định, `verify` tạm) để An nối vào
- [ ] `env.py`: `Task`, `reset(seed)` sinh DB SQLite in-memory tất định theo seed, dùng `random.Random(f"{seed}-A")` / `f"{seed}-B"` (không dùng `hash()`, không dùng `seed + 1000`)
- [ ] `tasks.py`: template tier easy (đếm/lọc), medium (join + group by), hard (having/subquery); câu hỏi tiếng Việt; task `ordered` phải `ORDER BY` trên khoá duy nhất
- [ ] `reset` tự bốc lại (tất định) khi gold rỗng hoặc **gold ở snapshot A = gold ở snapshot B**
- [ ] `step(task, action)` trả quan sát (kết quả hoặc lỗi)
- [ ] `verifier.py`: trích SQL → DB in-memory mới + `query_only` → một câu lệnh (để `conn.execute` báo lỗi, không tách theo `;`) → timeout → so multiset → kiểm snapshot B
- [ ] `verify` trả đủ mã lý do: `PASS`, `FAIL_NO_SQL`, `FAIL_NOT_READONLY`, `FAIL_MULTI_STATEMENT`, `FAIL_SQL_ERROR`, `FAIL_TIMEOUT`, `FAIL_EMPTY_OUTPUT`, `FAIL_WRONG_RESULT`, `FAIL_WRONG_ON_SNAPSHOT_B`
- [ ] `normalize_sql(sql) -> str` cho An dedupe
- [ ] Test: `gold_sql` của ≥ 200 seed đều PASS qua chính `verify`
- [ ] Push bản hoàn chỉnh trước **Cổng 1 (T+45)** và nhắn An

**T+45–60**
- [ ] Đọc kết quả pilot của An (p, giây/lượt), xem vài output thật của qwen, sửa task/verifier nếu có lỗi lộ ra
- [ ] **T+60: đóng băng `env.py` + `tasks.py`**, push, nhắn An bắt đầu chạy lớn. Từ đây chỉ sửa `verifier.py` và `tests/`

**T+60–80 · Red team**
- [ ] Viết test cho 9 ca lừa: hằng số, rỗng, `SELECT *`, DELETE (kể cả `WITH ... DELETE`), CTE vô hạn, backtick, hai khối SQL, đáp án trong prompt, LIMIT may mắn
- [ ] Ghi kết quả từng ca (lọt hay không, nếu lọt thì vá thế nào) vào `lab/docs/redteam.md`
- [ ] Vá verifier, chạy lại toàn bộ test, push, nhắn An `pull` để chấm lại

**T+80–95**
- [ ] `git pull` `data/raw.jsonl` của An, chạy `filter.py --out <thư mục tạm>` kiểm số trước khi An chốt (không commit)
- [ ] Viết `lab/docs/verifier.md`: verifier kiểm gì, danh sách mã lý do, giới hạn đã biết
- [ ] Kiểm tay ~15 mẫu ngẫu nhiên (trộn PASS/FAIL) → `data/audit_hung.csv`; tính "đồng ý X/15", ghi ca lệch
- [ ] Duyệt các con số trong README của An khớp `stats.json`

## An · Dataset + README

**T+15–45**
- [ ] `model.py`: hàm gọi qwen qua Ollama (API kiểu OpenAI), đọc tên model từ cấu hình; xử lý trường hợp qwen xuất "thinking" (tắt hoặc cắt bỏ trước khi chấm)
- [ ] Prompt: schema + câu hỏi + quy định trả lời một khối SQL; không lộ `gold_sql`
- [ ] `generate.py`: mỗi `(task, run_idx)` ghi một dòng vào `data/raw.jsonl`, **chỉ thêm cuối file**, chạy dở rồi chạy tiếp được
- [ ] `filter.py --in --out`: đọc raw → `verify` → ghi `kept.jsonl`, `rejected.jsonl` (kèm lý do), `stats.json`; dedupe bằng `normalize_sql`
- [ ] `filter.py` dựng lại prompt từ `reset(seed)`, so với `prompt` đã lưu; khác thì dừng và báo lỗi
- [ ] Test đường ống bằng verifier giả và "model lười" giả; sau T+20 nối vào bản khung của Hưng
- [ ] **Cổng 1 (T+45):** 3 task chạy thông end-to-end cùng Hưng

**T+45–60 · Pilot**
- [ ] Chạy 10 task × 4 lượt; ghi giây/lượt và pass rate p; commit `raw.jsonl` pilot cho Hưng xem
- [ ] Chọn N và k vừa khung ~25 phút chạy nền; nếu p ≈ 0 hoặc ≈ 1 thì cùng Hưng chỉnh độ khó
- [ ] Ghi cấu hình: model + tag, temperature, seed, ngày

**T+60–80**
- [ ] Chờ Hưng báo đã đóng băng `env.py` + `tasks.py`, `pull`, rồi mới chạy lớn
- [ ] Chạy sinh dữ liệu lớn ở nền (resume được nếu đứt); commit `raw.jsonl` định kỳ
- [ ] Trong lúc chờ: dựng khung `lab/README.md` (8 mục trong plan.md)

**T+80–95**
- [ ] `pull` bản verifier đã vá của Hưng, chạy lại `filter.py`, commit `data/`; `stats.json` đủ: N, k, tổng lượt, PASS, giữ sau dedupe, task theo ba nhóm, histogram lý do FAIL
- [ ] Chọn 3–5 mẫu bị loại kèm lý do cho README
- [ ] Kiểm tay ~15 mẫu ngẫu nhiên khác tập của Hưng → `data/audit_an.csv`
- [ ] Dán `lab/docs/verifier.md` và `lab/docs/redteam.md` vào mục 3 và 4 của `lab/README.md`
- [ ] Hoàn thành README: mọi số từ `stats.json`, có lệnh chạy lại, có mục "còn thiếu / giới hạn"

## T+95–105 · Cổng 2 và nộp

**Cả hai**
- [ ] **Cổng 2:** README đủ 8 mục, vừa một trang, không có số gõ tay không đối chiếu được
- [ ] Mỗi người tự điền **mục cá nhân của mình** trong TEAM.md: phần việc, đóng góp cụ thể, bằng chứng (file/commit + lệnh chạy lại)
- [ ] Ghi một dòng về AI coding assistant nếu có dùng (README và mục cá nhân)
- [ ] Phần chưa chạy: ghi đúng tình trạng trong README và TEAM.md

**Hưng**
- [ ] Điền họ tên đầy đủ + MSSV của cả hai vào bảng TEAM.md (An gửi MSSV cho Hưng); dòng 3 để trống
- [ ] Soát repo không có key API hay dữ liệu cá nhân; `.env` nằm trong `.gitignore`
- [ ] **Clone sạch về thư mục khác, chạy lại theo README, số khớp `stats.json`**

**An**
- [ ] `git pull --rebase`, push bản cuối của `data/` và `lab/README.md`

**Cả hai**
- [ ] Nộp trong khung **12:45–13:00**

## Đường cắt nếu trễ (bỏ từ trên xuống)

1. Bỏ tier hard
2. Giảm N hoặc k, ghi rõ trong README
3. Bỏ ca lừa #7–#9
4. **Không bỏ:** red team ≥ 4 ca và README trung thực
