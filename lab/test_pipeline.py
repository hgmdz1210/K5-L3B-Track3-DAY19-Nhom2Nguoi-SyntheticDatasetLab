"""Test đường ống của An: prompt, model lười, model gold, resume, dedupe, lệch prompt.

Không nằm trong lab/tests (thư mục của Hưng). Chạy:
  python -m pytest lab/test_pipeline.py
"""
from __future__ import annotations

import json

import pytest

from env import reset
from filter import filter_runs
from generate import generate_runs
from model import build_prompt, strip_thinking
from verifier import Verdict


def _lazy(prompt, *, temperature, seed, run_idx):
    return "Tôi không viết SQL cho câu này."


def _gold(prompt, *, temperature, seed, run_idx):
    task = reset(seed)
    sql = task.gold_sql
    if run_idx % 2 == 1:
        # Thêm trắng và dấu ; cuối, không đụng khoảng trắng trong chuỗi literal.
        sql = "\n  " + sql + " ; "
    return f"Giải thích ngắn.\n```sql\n{sql}\n```\n"


def test_prompt_hides_gold_and_is_stable():
    for seed in range(40):
        task = reset(seed)
        prompt = build_prompt(task)
        assert task.gold_sql not in prompt
        assert "gold_sql" not in prompt
        assert task.question in prompt
        assert task.schema_sql in prompt
        assert prompt == build_prompt(reset(seed))


def test_strip_thinking_keeps_sql():
    raw = "<think>suy nghĩ dài</think>\n```sql\nSELECT 1\n```"
    assert strip_thinking(raw) == "```sql\nSELECT 1\n```"
    assert strip_thinking("<think>cụt, không đóng") == ""


def test_lazy_model_is_all_fail_no_sql(tmp_path):
    raw = tmp_path / "raw.jsonl"
    assert generate_runs(n=3, k=1, out=raw, model_fn=_lazy, model_name="lazy", temperature=0.8) == 3
    stats = filter_runs(raw, tmp_path)
    assert stats["N"] == 3 and stats["k"] == 1 and stats["total_runs"] == 3
    assert stats["pass"] == 0 and stats["kept_after_dedupe"] == 0
    assert stats["fail_histogram"]["FAIL_NO_SQL"] == 3
    assert stats["tasks"]["all_fail"] == 3
    assert len((tmp_path / "rejected.jsonl").read_text(encoding="utf-8").splitlines()) == 3
    assert (tmp_path / "kept.jsonl").read_text(encoding="utf-8") == ""


def test_gold_model_three_tasks_pass_and_dedupe(tmp_path):
    raw = tmp_path / "raw.jsonl"
    generate_runs(n=3, k=2, out=raw, model_fn=_gold, model_name="gold", temperature=0.0)
    stats = filter_runs(raw, tmp_path)
    assert stats["pass"] == 6
    assert stats["kept_after_dedupe"] == 3
    assert stats["tasks"]["all_pass"] == 3
    assert stats["tasks"]["both_pass_and_fail"] == 0
    kept = [json.loads(line) for line in (tmp_path / "kept.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(kept) == 3
    assert {row["reason"] for row in kept} == {"PASS"}


def test_generate_is_append_only_and_resumes(tmp_path):
    raw = tmp_path / "raw.jsonl"
    calls = []

    def lazy(prompt, *, temperature, seed, run_idx):
        calls.append((seed, run_idx))
        return "không"

    assert generate_runs(n=2, k=2, out=raw, model_fn=lazy, model_name="lazy") == 4
    first = raw.read_bytes()
    assert generate_runs(n=2, k=2, out=raw, model_fn=lazy, model_name="lazy") == 0
    assert raw.read_bytes() == first
    assert generate_runs(n=3, k=2, out=raw, model_fn=lazy, model_name="lazy") == 2
    text = raw.read_bytes()
    assert text.startswith(first)
    assert len(calls) == 6


def test_prompt_mismatch_stops_before_writing(tmp_path):
    raw = tmp_path / "raw.jsonl"
    generate_runs(n=2, k=1, out=raw, model_fn=_lazy, model_name="lazy")
    rows = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines()]
    rows[1]["prompt"] = rows[1]["prompt"] + "\nđã sửa"
    raw.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8", newline="\n")
    with pytest.raises(SystemExit, match="prompt lệch"):
        filter_runs(raw, tmp_path)
    assert not (tmp_path / "stats.json").exists()


def test_fake_verifier_dedupes_on_normalized_sql(tmp_path):
    raw = tmp_path / "raw.jsonl"
    generate_runs(n=1, k=3, out=raw, model_fn=_lazy, model_name="lazy")
    rows = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines()]
    rows[0]["output"] = "```sql\nSELECT  1\n```"
    rows[1]["output"] = "select 1;"
    rows[2]["output"] = "không có"
    raw.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8", newline="\n")

    def fake_verify(task, output):
        if "select" in output.lower():
            return Verdict(True, "PASS", "SELECT  1;" if "SELECT" in output else "select 1")
        return Verdict(False, "FAIL_NO_SQL", None)

    stats = filter_runs(raw, tmp_path, verify_fn=fake_verify)
    assert stats["pass"] == 2
    assert stats["kept_after_dedupe"] == 1
    assert stats["duplicates_after_dedupe"] == 1
    duplicate = json.loads((tmp_path / "duplicates.jsonl").read_text(encoding="utf-8"))
    assert duplicate["reason"] == "PASS"
    assert duplicate["filter_reason"] == "DUPLICATE_SQL"
    assert duplicate["duplicate_of"] == {"seed": 0, "run_idx": 0}
    assert duplicate["run_idx"] == 1
    rejected = json.loads((tmp_path / "rejected.jsonl").read_text(encoding="utf-8"))
    assert rejected["reason"] == "FAIL_NO_SQL"
    assert stats["total_runs"] == stats["kept_after_dedupe"] + len([rejected]) + stats["duplicates_after_dedupe"]
    assert stats["fail_histogram"]["FAIL_NO_SQL"] == 1
    assert stats["filter_rejection_histogram"]["FAIL_NO_SQL"] == 1
    assert stats["filter_rejection_histogram"]["DUPLICATE_SQL"] == 1
    assert sum(stats["filter_rejection_histogram"].values()) + stats["kept_after_dedupe"] == stats["total_runs"]
    assert stats["tasks"]["both_pass_and_fail"] == 1
    assert stats["tasks"]["at_least_one_pass"] == 1


def test_prompt_v3_keeps_diacritics_in_values():
    prompt = build_prompt(reset(0))
    assert "Giá trị chuỗi trong điều kiện giữ nguyên có dấu" in prompt
    assert "viết không dấu" not in prompt
    assert "'đồ gia dụng'" in prompt


def test_stats_json_uses_lf_line_endings(tmp_path):
    raw = tmp_path / "raw.jsonl"
    generate_runs(n=1, k=1, out=raw, model_fn=_lazy, model_name="lazy")

    def fake_verify(task, output):
        return Verdict(False, "FAIL_NO_SQL", None)

    filter_runs(raw, tmp_path, verify_fn=fake_verify)
    assert b"\r\n" not in (tmp_path / "stats.json").read_bytes()
