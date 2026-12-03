"""Chấm raw bằng verify, ghi kept, rejected, duplicates và stats.

Chủ file: Phạm Thanh An.
Tham số: --in data/raw.jsonl --out <thư mục> (mặc định data/). Hưng chạy với --out thư mục khác.
Dựng lại prompt từ reset(seed); khác prompt đã lưu thì dừng và báo lỗi.

Chạy từ thư mục gốc repo:
  python lab/filter.py --in data/raw.jsonl --out data
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from env import reset  # noqa: E402
from model import build_prompt  # noqa: E402
from verifier import REASONS, normalize_sql, verify  # noqa: E402

REPO = ROOT.parent
DEFAULT_RAW = REPO / "data" / "raw.jsonl"
DEFAULT_OUT = REPO / "data"

FAIL_REASONS = tuple(r for r in REASONS if r != "PASS")


def _read_rows(path: Path) -> list[dict]:
    if not path.exists():
        raise SystemExit(f"không thấy {path}")
    rows = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise SystemExit(f"{path}:{i}: JSON lỗi: {e}") from e
    return rows


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8", newline="\n")


def _check_prompt(row: dict):
    try:
        seed = int(row["seed"])
    except (KeyError, TypeError, ValueError) as e:
        raise SystemExit(f"dòng thiếu seed hợp lệ: {row!r}") from e
    task = reset(seed)
    fresh = build_prompt(task)
    stored = row.get("prompt")
    if fresh != stored:
        raise SystemExit(
            "prompt lệch với reset(seed) hiện tại: "
            f"task_id={row.get('task_id')} seed={seed} run_idx={row.get('run_idx')}. "
            "env.py hoặc tasks.py đã đổi sau khi sinh, hoặc prompt không do build_prompt tạo. "
            "Dừng, không ghi kept/rejected/stats."
        )
    if row.get("task_id") not in (None, task.task_id):
        raise SystemExit(
            f"task_id lưu {row.get('task_id')} khác reset({seed}) -> {task.task_id}")
    return task


def filter_runs(in_path: Path, out_dir: Path, verify_fn=verify) -> dict:
    """Chấm toàn bộ raw. Trả stats. Lệch prompt thì SystemExit trước khi ghi file."""
    rows = _read_rows(in_path)
    checked = [(row, _check_prompt(row)) for row in rows]

    kept: list[dict] = []
    rejected: list[dict] = []
    duplicates: list[dict] = []
    seen: dict[tuple[str, str], dict] = {}
    reasons_by_task: dict[str, list[str]] = defaultdict(list)
    tier_of: dict[str, str] = {}
    n_pass = 0

    for row, task in checked:
        verdict = verify_fn(task, row.get("output") or "")
        tier_of[task.task_id] = task.tier
        reasons_by_task[task.task_id].append(verdict.reason)
        enriched = dict(row)
        enriched["reason"] = verdict.reason
        enriched["tier"] = task.tier
        enriched["extracted_sql"] = verdict.extracted_sql
        if not verdict.passed:
            rejected.append(enriched)
            continue
        n_pass += 1
        norm = normalize_sql(verdict.extracted_sql or "")
        enriched["normalized_sql"] = norm
        key = (task.task_id, norm)
        if key in seen:
            enriched["filter_reason"] = "DUPLICATE_SQL"
            enriched["duplicate_of"] = {"seed": seen[key]["seed"], "run_idx": seen[key]["run_idx"]}
            duplicates.append(enriched)
            continue
        seen[key] = row
        kept.append(enriched)

    histogram = {reason: 0 for reason in FAIL_REASONS}
    for reasons in reasons_by_task.values():
        for reason in reasons:
            if reason in histogram:
                histogram[reason] += 1

    at_least_one_pass = both = uniform = all_pass = all_fail = 0
    for reasons in reasons_by_task.values():
        has_pass = any(r == "PASS" for r in reasons)
        has_fail = any(r != "PASS" for r in reasons)
        if has_pass:
            at_least_one_pass += 1
        if has_pass and has_fail:
            both += 1
        if has_pass and not has_fail:
            all_pass += 1
            uniform += 1
        if has_fail and not has_pass:
            all_fail += 1
            uniform += 1

    by_tier: dict[str, dict[str, int]] = {}
    for task_id, reasons in reasons_by_task.items():
        tier = tier_of[task_id]
        bucket = by_tier.setdefault(tier, {"tasks": 0, "runs": 0, "pass": 0})
        bucket["tasks"] += 1
        bucket["runs"] += len(reasons)
        bucket["pass"] += sum(1 for r in reasons if r == "PASS")

    counts = [len(v) for v in reasons_by_task.values()]
    k = counts[0] if counts and len(set(counts)) == 1 else None
    models = sorted({str(r.get("model")) for r, _ in checked})
    temps = sorted({r.get("temperature") for r, _ in checked}, key=lambda x: (x is None, str(x)))
    elapsed = [r["elapsed_s"] for r, _ in checked if isinstance(r.get("elapsed_s"), (int, float))]
    stamps = [r["ts"] for r, _ in checked if r.get("ts")]
    total = len(rows)

    stats = {
        "N": len(reasons_by_task),
        "k": k,
        "total_runs": total,
        "pass": n_pass,
        "kept_after_dedupe": len(kept),
        "duplicates_after_dedupe": len(duplicates),
        "pass_rate": round(n_pass / total, 4) if total else 0,
        "tasks": {
            "at_least_one_pass": at_least_one_pass,
            "both_pass_and_fail": both,
            "all_pass_or_all_fail": uniform,
            "all_pass": all_pass,
            "all_fail": all_fail,
        },
        "fail_histogram": histogram,
        "filter_rejection_histogram": {**histogram, "DUPLICATE_SQL": len(duplicates)},
        "by_tier": by_tier,
        "model": models[0] if len(models) == 1 else models,
        "temperature": temps[0] if len(temps) == 1 else temps,
        "seconds_per_run_mean": round(sum(elapsed) / len(elapsed), 3) if elapsed else None,
        "first_ts": min(stamps) if stamps else None,
        "last_ts": max(stamps) if stamps else None,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    _write_jsonl(out_dir / "kept.jsonl", kept)
    _write_jsonl(out_dir / "rejected.jsonl", rejected)
    _write_jsonl(out_dir / "duplicates.jsonl", duplicates)
    (out_dir / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return stats


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Chấm raw.jsonl, ghi kept/rejected/duplicates/stats.")
    parser.add_argument("--in", dest="in_path", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--out", dest="out_dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    stats = filter_runs(args.in_path, args.out_dir)
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
