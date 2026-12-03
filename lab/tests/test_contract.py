"""Kiểm hợp đồng giữa Hưng và An: tên, trường, mã lý do không bị đổi."""
from dataclasses import fields

import env
import verifier


def test_task_fields():
    assert [f.name for f in fields(env.Task)] == [
        "task_id", "seed", "tier", "question", "schema_sql", "gold_sql", "ordered",
    ]


def test_verdict_fields():
    assert [f.name for f in fields(verifier.Verdict)] == ["passed", "reason", "extracted_sql"]


def test_reason_codes():
    assert verifier.REASONS == (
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


def test_functions_exist():
    for fn in (env.reset, env.step, verifier.verify, verifier.normalize_sql):
        assert callable(fn)
