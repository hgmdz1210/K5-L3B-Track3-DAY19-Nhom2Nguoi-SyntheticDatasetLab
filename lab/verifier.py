"""Verifier: chấm output của model, trả PASS/FAIL kèm lý do.

Chủ file: Đoàn Sỹ Hưng. Thiết kế: plan.md, mục "Thiết kế verifier".
"""
from __future__ import annotations

from dataclasses import dataclass

from env import Task

# Mã lý do cố định: An đếm theo danh sách này trong stats.json.
REASONS = (
    "PASS",
    "FAIL_NO_SQL",
    "FAIL_NOT_READONLY",
    "FAIL_MULTI_STATEMENT",
    "FAIL_SQL_ERROR",
    "FAIL_TIMEOUT",
    "FAIL_EMPTY_OUTPUT",
    "FAIL_WRONG_RESULT",
    "FAIL_WRONG_ON_SNAPSHOT_B",
)


@dataclass
class Verdict:
    passed: bool
    reason: str                # một giá trị trong REASONS
    extracted_sql: str | None


def verify(task: Task, model_output: str) -> Verdict:
    raise NotImplementedError


def normalize_sql(sql: str) -> str:
    """Chuẩn hoá khoảng trắng, chữ hoa/thường, dấu ; cuối: dùng để dedupe."""
    raise NotImplementedError
