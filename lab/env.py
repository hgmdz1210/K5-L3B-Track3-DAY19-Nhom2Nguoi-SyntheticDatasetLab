"""Environment: tạo task text-to-SQL theo seed.

Chủ file: Đoàn Sỹ Hưng. Hợp đồng: plan.md, mục "Hợp đồng giữa A và B".
Sau T+60 file này bị đóng băng (plan.md, quy tắc 9).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Task:
    task_id: str      # ví dụ "s0042"
    seed: int
    tier: str         # "easy" | "medium" | "hard"
    question: str     # tiếng Việt
    schema_sql: str   # CREATE TABLE ... đưa vào prompt
    gold_sql: str     # lời giải tham chiếu, KHÔNG đưa vào prompt
    ordered: bool     # True nếu thứ tự hàng là một phần của đáp án


def reset(seed: int) -> Task:
    """Trả về một task hợp lệ, tất định theo seed (bản nháp hỏng thì tự bốc lại)."""
    raise NotImplementedError


def step(task: Task, action: str) -> tuple[str, bool]:
    """action = output thô của model. Trả (quan sát, kết thúc?)."""
    raise NotImplementedError
