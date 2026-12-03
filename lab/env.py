"""Environment: tạo task text-to-SQL theo seed.

Chủ file: Đoàn Sỹ Hưng. Hợp đồng: plan.md, mục "Hợp đồng giữa A và B".
Sau T+60 file này bị đóng băng (plan.md, quy tắc 9).

Một episode có một bước: model nhận schema + câu hỏi, trả về một câu SELECT, episode kết thúc.
"""
from __future__ import annotations

from dataclasses import dataclass

import tasks

MAX_ATTEMPTS = 100


@dataclass
class Task:
    task_id: str      # ví dụ "s0042"
    seed: int
    tier: str         # "easy" | "medium" | "hard"
    question: str     # tiếng Việt
    schema_sql: str   # CREATE TABLE ... đưa vào prompt
    gold_sql: str     # lời giải tham chiếu, KHÔNG đưa vào prompt
    ordered: bool     # True nếu thứ tự hàng là một phần của đáp án


def canonical_rows(rows, ordered: bool) -> list[tuple]:
    """Dạng so sánh được: số (int hay float) làm tròn 6 chữ số; bỏ thứ tự hàng nếu không ordered."""
    def cell(v):
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return round(float(v), 6)
        return v
    out = [tuple(cell(v) for v in r) for r in rows]
    return out if ordered else sorted(out, key=repr)


def run_gold(task: Task, snapshot: str) -> list[tuple]:
    """Kết quả của lời giải tham chiếu trên snapshot "A" hoặc "B"."""
    return tasks.build_db(task.seed, snapshot).execute(task.gold_sql).fetchall()


def _is_healthy(task: Task) -> bool:
    a = canonical_rows(run_gold(task, "A"), task.ordered)
    b = canonical_rows(run_gold(task, "B"), task.ordered)
    return bool(a) and a != b


def reset(seed: int) -> Task:
    """Trả về một task hợp lệ, tất định theo seed (bản nháp hỏng thì tự bốc lại)."""
    for attempt in range(MAX_ATTEMPTS):
        tier, question, gold_sql, ordered = tasks.draft_task(seed, attempt)
        task = Task(f"s{seed:04d}", seed, tier, question, tasks.SCHEMA_SQL, gold_sql, ordered)
        if _is_healthy(task):
            return task
    raise RuntimeError(f"seed {seed}: không bốc được task lành sau {MAX_ATTEMPTS} lần")


def step(task: Task, action: str) -> tuple[str, bool]:
    """action = output thô của model. Trả (quan sát, kết thúc?); episode luôn kết thúc sau một bước."""
    from verifier import VerifierError, run_model_sql  # import muộn: verifier import env

    try:
        rows = run_model_sql(task, action, "A")
    except VerifierError as e:
        return f"error: {e.reason}", True
    return f"rows: {rows[:20]!r}", True
