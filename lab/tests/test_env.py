"""Environment: task tất định, task lành, step trả quan sát."""
import subprocess
import sys
from pathlib import Path

import env
import tasks

SEEDS = range(200)
LAB = Path(__file__).resolve().parents[1]


def test_reset_is_deterministic():
    assert env.reset(7) == env.reset(7)


def test_task_id_format():
    assert env.reset(42).task_id == "s0042"
    assert env.reset(42).seed == 42


def test_different_seeds_give_different_questions():
    assert len({env.reset(s).question for s in range(20)}) > 10


def test_all_tiers_appear():
    assert {env.reset(s).tier for s in SEEDS} == {"easy", "medium", "hard"}


def test_schema_is_given_and_gold_has_no_trailing_semicolon():
    t = env.reset(0)
    assert "CREATE TABLE orders" in t.schema_sql
    assert not t.gold_sql.rstrip().endswith(";")


def test_snapshot_data_is_deterministic():
    a1 = tasks.build_db(5, "A").execute("SELECT * FROM orders").fetchall()
    a2 = tasks.build_db(5, "A").execute("SELECT * FROM orders").fetchall()
    b = tasks.build_db(5, "B").execute("SELECT * FROM orders").fetchall()
    assert a1 == a2
    assert a1 != b


def test_reset_is_the_same_in_another_process():
    """Bắt lỗi dùng hash(): máy An và máy Hưng phải ra cùng task."""
    code = "import env; t = env.reset(3); print(t.question); print(env.run_gold(t, 'B'))"
    outs = [
        subprocess.run([sys.executable, "-c", code], cwd=LAB, capture_output=True,
                       text=True, encoding="utf-8", env={"PYTHONHASHSEED": str(h), "PYTHONIOENCODING": "utf-8",
                                                         "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", "")},
                       check=True).stdout
        for h in (1, 2)
    ]
    assert outs[0] == outs[1]


def test_gold_is_nonempty_and_differs_between_snapshots():
    for s in SEEDS:
        t = env.reset(s)
        a = env.canonical_rows(env.run_gold(t, "A"), t.ordered)
        b = env.canonical_rows(env.run_gold(t, "B"), t.ordered)
        assert a, f"seed {s}: gold rỗng"
        assert a != b, f"seed {s}: gold giống nhau ở hai snapshot"


def test_ordered_tasks_break_ties_on_id():
    ordered = [env.reset(s) for s in SEEDS if env.reset(s).ordered]
    assert ordered, "không có task ordered nào"
    for t in ordered:
        assert "ORDER BY" in t.gold_sql.upper() and ".id" in t.gold_sql.split("ORDER BY")[-1]


def test_canonical_rows_treats_int_and_float_alike_and_ignores_order():
    assert env.canonical_rows([(2, "b"), (1.0, "a")], ordered=False) == \
        env.canonical_rows([(1, "a"), (2.0000000001, "b")], ordered=False)
    assert env.canonical_rows([(1,), (2,)], ordered=True) != env.canonical_rows([(2,), (1,)], ordered=True)


def test_step_runs_sql_and_ends_episode():
    t = env.reset(0)
    obs, done = env.step(t, f"```sql\n{t.gold_sql}\n```")
    assert done is True
    assert obs.startswith("rows:")


def test_step_reports_error_reason():
    obs, done = env.step(env.reset(0), "DELETE FROM orders")
    assert done is True
    assert obs == "error: FAIL_NOT_READONLY"
