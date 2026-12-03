"""Verifier: chấm output của model, trả PASS/FAIL kèm lý do.

Chủ file: Đoàn Sỹ Hưng. Thiết kế: plan.md, mục "Thiết kế verifier".

Thứ tự kiểm:
  1. output rỗng                          -> FAIL_EMPTY_OUTPUT
  2. bỏ <think>...</think>, lấy khối ```sql``` ĐẦU TIÊN; không có khối thì lấy từ dòng đầu tiên
     bắt đầu bằng một từ khoá SQL tới hết; không có gì -> FAIL_NO_SQL
  3. bắt đầu bằng từ khoá ghi (DELETE, ATTACH, PRAGMA, ...) -> FAIL_NOT_READONLY
     (chỉ để ra mã lý do rõ; hàng rào thật là authorizer ở bước 4)
  4. chạy trên DB in-memory mới, có query_only + authorizer chỉ cho đọc + giới hạn thời gian:
     nhiều câu lệnh -> FAIL_MULTI_STATEMENT, ghi/ATTACH -> FAIL_NOT_READONLY,
     quá giờ -> FAIL_TIMEOUT, lỗi khác (kể cả exception lạ) -> FAIL_SQL_ERROR
  5. so với gold trên snapshot A -> FAIL_WRONG_RESULT; trên snapshot B -> FAIL_WRONG_ON_SNAPSHOT_B;
     trên snapshot C (B + ca biên, ví dụ mỗi thành phố có một khách chưa có đơn) -> FAIL_WRONG_ON_EDGE_CASES
"""
from __future__ import annotations

import re
import sqlite3
import time
from dataclasses import dataclass

import tasks
from env import Task, canonical_rows, run_gold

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
    "FAIL_WRONG_ON_EDGE_CASES",
)

TIME_LIMIT_S = 1.0  # cho mỗi snapshot

_THINK_PAIR = re.compile(r"<think>.*?</think>", re.S | re.I)
_THINK_OPEN = re.compile(r"<think>.*", re.S | re.I)  # bị cắt giữa chừng, không có </think>
_FENCE = re.compile(r"```[ \t]*(?:sqlite|sql)?[ \t]*\n?(.*?)```", re.S | re.I)
_STRAY_FENCE = re.compile(r"```[ \t]*(?:sqlite|sql)?", re.I)
_SQL_LINE = re.compile(
    r"^[ \t]*(SELECT|WITH|INSERT|UPDATE|DELETE|REPLACE|DROP|CREATE|ALTER|ATTACH|DETACH|PRAGMA|VACUUM)\b",
    re.I | re.M)
_WRITE_PREFIX = re.compile(
    r"(INSERT|UPDATE|DELETE|REPLACE|DROP|CREATE|ALTER|ATTACH|DETACH|PRAGMA|VACUUM|REINDEX|ANALYZE"
    r"|BEGIN|COMMIT|ROLLBACK|SAVEPOINT|RELEASE)\b", re.I)
_LEADING_COMMENTS = re.compile(r"^(\s*(--[^\n]*(\n|$)|/\*.*?\*/))*\s*", re.S)
_READ_ONLY_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
                      sqlite3.SQLITE_RECURSIVE}


@dataclass
class Verdict:
    passed: bool
    reason: str                # một giá trị trong REASONS
    extracted_sql: str | None


class VerifierError(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def extract_sql(model_output: str) -> str | None:
    text = _THINK_OPEN.sub("", _THINK_PAIR.sub("", model_output))
    block = _FENCE.search(text)
    if block:
        sql = block.group(1)
    else:
        line = _SQL_LINE.search(text)
        sql = text[line.start():] if line else ""
        sql = _STRAY_FENCE.sub("", sql)  # ``` mồ côi (không có cặp), ví dụ chỉ có ``` đóng
    sql = sql.strip()
    return sql or None


def _authorizer(action, arg1, arg2, db_name, trigger):
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() == "load_extension":
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK if action in _READ_ONLY_ACTIONS else sqlite3.SQLITE_DENY


def _execute(seed: int, snapshot: str, sql: str) -> list[tuple]:
    body = _LEADING_COMMENTS.sub("", sql, count=1)
    if _WRITE_PREFIX.match(body):
        raise VerifierError("FAIL_NOT_READONLY")

    conn = tasks.build_db(seed, snapshot)
    conn.execute("PRAGMA query_only = ON")
    conn.set_authorizer(_authorizer)
    deadline = time.monotonic() + TIME_LIMIT_S
    conn.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 1000)
    try:
        return conn.execute(sql).fetchall()
    except (sqlite3.ProgrammingError, sqlite3.Warning) as e:
        if "one statement" in str(e):
            raise VerifierError("FAIL_MULTI_STATEMENT") from e
        raise VerifierError("FAIL_SQL_ERROR") from e
    except sqlite3.Error as e:
        msg = str(e).lower()
        if "interrupted" in msg:
            raise VerifierError("FAIL_TIMEOUT") from e
        if "readonly" in msg or "not authorized" in msg:
            raise VerifierError("FAIL_NOT_READONLY") from e
        raise VerifierError("FAIL_SQL_ERROR") from e
    except Exception as e:  # mọi exception khác cũng là FAIL, không bao giờ PASS
        raise VerifierError("FAIL_SQL_ERROR") from e
    finally:
        conn.close()


def run_model_sql(task: Task, model_output: str, snapshot: str) -> list[tuple]:
    """Trích SQL từ output và chạy trên một snapshot. Lỗi -> VerifierError(reason)."""
    if not model_output.strip():
        raise VerifierError("FAIL_EMPTY_OUTPUT")
    sql = extract_sql(model_output)
    if sql is None:
        raise VerifierError("FAIL_NO_SQL")
    return _execute(task.seed, snapshot, sql)


def verify(task: Task, model_output: str) -> Verdict:
    if not model_output.strip():
        return Verdict(False, "FAIL_EMPTY_OUTPUT", None)
    sql = extract_sql(model_output)
    if sql is None:
        return Verdict(False, "FAIL_NO_SQL", None)
    try:
        for snapshot, reason in (("A", "FAIL_WRONG_RESULT"), ("B", "FAIL_WRONG_ON_SNAPSHOT_B"),
                                 ("C", "FAIL_WRONG_ON_EDGE_CASES")):
            got = canonical_rows(_execute(task.seed, snapshot, sql), task.ordered)
            if got != canonical_rows(run_gold(task, snapshot), task.ordered):
                return Verdict(False, reason, sql)
    except VerifierError as e:
        return Verdict(False, e.reason, sql)
    return Verdict(True, "PASS", sql)


def normalize_sql(sql: str) -> str:
    """Chuẩn hoá khoảng trắng, chữ hoa/thường, dấu ; cuối: dùng để dedupe."""
    return re.sub(r"\s+", " ", sql).strip().rstrip(";").strip().lower()
