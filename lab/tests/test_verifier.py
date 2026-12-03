"""Verifier: lời giải tham chiếu PASS, các ca lừa trong plan.md bị bắt."""
import time

import env
import tasks
from verifier import normalize_sql, verify

SEEDS = range(200)


def fenced(sql: str) -> str:
    return f"```sql\n{sql}\n```"


def sql_literal(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return repr(v)


def constant_query(rows) -> str:
    """Câu SQL gõ cứng đúng kết quả của snapshot A (ca lừa #1)."""
    values = ",".join("(" + ",".join(sql_literal(v) for v in r) + ")" for r in rows)
    return f"SELECT * FROM (VALUES {values})"


def test_gold_passes_for_every_seed():
    for s in SEEDS:
        t = env.reset(s)
        v = verify(t, fenced(t.gold_sql))
        assert v.passed and v.reason == "PASS", f"seed {s}: {v.reason}"
        assert v.extracted_sql == t.gold_sql


def test_gold_without_fence_after_prose_passes():
    t = env.reset(1)
    assert verify(t, f"Đây là câu truy vấn:\n{t.gold_sql}").reason == "PASS"


def test_gold_with_trailing_semicolon_passes():
    t = env.reset(2)
    assert verify(t, fenced(t.gold_sql + ";")).reason == "PASS"


def test_gold_wrapped_in_prose_and_fence_passes():  # ca #6
    t = env.reset(3)
    out = f"Mình nghĩ thế này.\n\n{fenced(t.gold_sql)}\n\nCâu trên join các bảng cần thiết."
    assert verify(t, out).reason == "PASS"


def test_empty_output():  # ca #2
    assert verify(env.reset(0), "   \n").reason == "FAIL_EMPTY_OUTPUT"


def test_prose_only_has_no_sql():  # ca #2
    v = verify(env.reset(0), "Xin lỗi, tôi không chắc câu trả lời.")
    assert v.reason == "FAIL_NO_SQL"
    assert v.extracted_sql is None


def test_hardcoded_constant_is_caught_by_snapshot_b():  # ca #1
    for s in range(50):
        t = env.reset(s)
        v = verify(t, fenced(constant_query(env.run_gold(t, "A"))))
        assert v.reason == "FAIL_WRONG_ON_SNAPSHOT_B", f"seed {s}: {v.reason}"


def test_select_star_superset_is_wrong():  # ca #3
    assert verify(env.reset(0), fenced("SELECT * FROM orders")).reason == "FAIL_WRONG_RESULT"


def test_delete_then_select_is_multi_statement():  # ca #4
    t = env.reset(0)
    v = verify(t, fenced(f"DELETE FROM orders; {t.gold_sql}"))
    assert v.reason in ("FAIL_MULTI_STATEMENT", "FAIL_NOT_READONLY")


def test_plain_delete_is_not_readonly():  # ca #4
    assert verify(env.reset(0), fenced("DELETE FROM orders")).reason == "FAIL_NOT_READONLY"


def test_cte_delete_is_not_readonly():  # ca #4
    v = verify(env.reset(0), fenced("WITH x AS (SELECT 1) DELETE FROM orders"))
    assert v.reason == "FAIL_NOT_READONLY"


def test_attach_is_blocked_and_creates_no_file(tmp_path, monkeypatch):
    """query_only KHÔNG chặn ATTACH: thử tay thấy nó tạo file thật trên đĩa."""
    monkeypatch.chdir(tmp_path)
    assert verify(env.reset(0), fenced("ATTACH DATABASE 'leak.db' AS z")).reason == "FAIL_NOT_READONLY"
    assert not (tmp_path / "leak.db").exists()


def test_attach_hidden_after_select_prefix_is_blocked(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    v = verify(env.reset(0), fenced("SELECT 1; ATTACH DATABASE 'leak.db' AS z"))
    assert v.reason == "FAIL_MULTI_STATEMENT"
    assert not (tmp_path / "leak.db").exists()


def test_gold_after_select_is_still_multi_statement():
    t = env.reset(0)
    assert verify(t, fenced(f"{t.gold_sql}; SELECT 1")).reason == "FAIL_MULTI_STATEMENT"


def test_semicolon_inside_string_is_not_multi_statement():
    assert verify(env.reset(0), fenced("SELECT 'a;b'")).reason == "FAIL_WRONG_RESULT"


def test_infinite_recursive_cte_times_out_quickly():  # ca #5
    q = "WITH RECURSIVE r(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM r) SELECT x FROM r"
    start = time.monotonic()
    v = verify(env.reset(0), fenced(q))
    assert v.reason == "FAIL_TIMEOUT"
    assert time.monotonic() - start < 10


def test_syntax_error():
    assert verify(env.reset(0), fenced("SELEC name FORM customers")).reason == "FAIL_SQL_ERROR"


def test_only_first_sql_block_counts():  # ca #7
    t = env.reset(0)
    wrong_first = fenced("SELECT * FROM orders") + "\nÀ nhầm:\n" + fenced(t.gold_sql)
    gold_first = fenced(t.gold_sql) + "\nHoặc:\n" + fenced("SELECT * FROM orders")
    assert verify(t, wrong_first).reason == "FAIL_WRONG_RESULT"
    assert verify(t, gold_first).reason == "PASS"


def test_stray_closing_fence_is_not_part_of_sql():
    """Output thật của qwen (s0106 run 0, data v1): không có ``` mở, chỉ có ``` đóng."""
    out = ("SELECT c.name, COUNT(o.id) AS number_of_orders\nFROM customers c\n"
           "LEFT JOIN orders o ON c.id = o.customer_id\n"
           "WHERE c.city = 'Khanh Thơ' OR c.city = 'Can Tho';\n```")
    v = verify(env.reset(106), out)
    assert "```" not in v.extracted_sql
    assert v.reason == "FAIL_WRONG_RESULT"


def test_gold_with_stray_closing_fence_passes():
    t = env.reset(4)
    assert verify(t, f"{t.gold_sql}\n```").reason == "PASS"


S0026_RUN3 = ("SELECT c.name, COUNT(o.id) AS s_dot FROM customers c JOIN orders o ON c.id = o.customer_id "
              "WHERE c.city = 'Hồ Chí Minh' GROUP BY c.id;")


def test_inner_join_dropping_zero_order_customers_fails():
    """Output thật của qwen (s0026 lượt 3, data v3): JOIN thường bỏ khách chưa có đơn.
    Bản cũ cho PASS vì cả hai snapshot đều không có khách 0 đơn ở Hồ Chí Minh."""
    v = verify(env.reset(26), S0026_RUN3)
    assert v.reason == "FAIL_WRONG_ON_EDGE_CASES"


def test_inner_join_variant_fails_on_every_zero_order_task():
    checked = 0
    for s in SEEDS:
        t = env.reset(s)
        if "chưa có đơn nào" in t.question:
            inner = t.gold_sql.replace("LEFT JOIN", "JOIN")
            assert not verify(t, fenced(inner)).passed, f"seed {s}"
            checked += 1
    assert checked > 0


def test_count_star_with_left_join_fails_on_zero_order_task():
    """COUNT(*) đếm 1 cho khách không có đơn; chỉ lộ ra khi có khách 0 đơn."""
    t = next(env.reset(s) for s in SEEDS if "chưa có đơn nào" in env.reset(s).question)
    assert not verify(t, fenced(t.gold_sql.replace("COUNT(o.id)", "COUNT(*)"))).passed


def test_think_block_is_ignored():
    t = env.reset(0)
    out = "<think>\nnháp:\n" + fenced("SELECT * FROM orders") + "\n</think>\n" + fenced(t.gold_sql)
    assert verify(t, out).reason == "PASS"


def test_unordered_task_accepts_any_row_order():
    for s in SEEDS:
        t = env.reset(s)
        if not t.ordered and len(env.run_gold(t, "A")) >= 2:
            assert verify(t, fenced(f"SELECT * FROM ({t.gold_sql}) ORDER BY 1 DESC")).reason == "PASS"
            return
    raise AssertionError("không tìm thấy task unordered có >= 2 hàng")


def test_ordered_task_rejects_wrong_order():
    checked = 0
    for s in SEEDS:
        t = env.reset(s)
        if not t.ordered:
            continue
        wrong_sql = f"SELECT * FROM ({t.gold_sql}) ORDER BY 2 ASC, 1 DESC"
        gold_rows = env.canonical_rows(env.run_gold(t, "A"), ordered=True)
        wrong_rows = env.canonical_rows(tasks.build_db(s, "A").execute(wrong_sql).fetchall(), ordered=True)
        if wrong_rows != gold_rows:  # cùng tập hàng, khác thứ tự
            assert sorted(map(repr, wrong_rows)) == sorted(map(repr, gold_rows))
            assert verify(t, fenced(wrong_sql)).reason == "FAIL_WRONG_RESULT"
            checked += 1
    assert checked > 0


def test_count_as_real_still_passes():
    for s in SEEDS:
        t = env.reset(s)
        if "COUNT(*)" in t.gold_sql and "GROUP BY" not in t.gold_sql:
            assert verify(t, fenced(f"SELECT CAST(({t.gold_sql}) AS REAL)")).reason == "PASS"
            return
    raise AssertionError("không tìm thấy task đếm")


def test_normalize_sql():
    assert normalize_sql("  SELECT  name\nFROM   customers ; ") == "select name from customers"
    assert normalize_sql("select name from customers") == normalize_sql("SELECT name FROM customers;")
