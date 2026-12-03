"""Sinh nhiều lượt cho mỗi task, ghi vào data/raw.jsonl (chỉ thêm cuối file, chạy tiếp được).

Chủ file: Phạm Thanh An. Định dạng một dòng: plan.md, mục "Hợp đồng giữa A và B".

Chạy từ thư mục gốc repo:
  python lab/generate.py --n 10 --k 4
Lượt đã có (cùng seed, cùng run_idx) được bỏ qua. Xoá data/raw.jsonl nếu muốn sinh lại từ đầu.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from env import reset  # noqa: E402
from model import build_prompt, complete, load_config  # noqa: E402

REPO = ROOT.parent
DEFAULT_RAW = REPO / "data" / "raw.jsonl"


def _read_rows(path: Path) -> list[dict]:
    """Đọc jsonl. Dòng cuối bị cắt (process chết giữa chừng) thì bỏ dòng đó, giữ các dòng trước."""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return []
    lines = text.splitlines()
    rows: list[dict] = []
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            if i == len(lines) - 1:
                path.write_text(
                    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                    encoding="utf-8", newline="\n")
                return rows
            raise SystemExit(f"{path}:{i + 1}: dòng JSON hỏng, không phải dòng cuối: {e}") from e
    return rows


def completed_keys(path: Path) -> set[tuple[int, int]]:
    return {(int(r["seed"]), int(r["run_idx"])) for r in _read_rows(path)}


def generate_runs(
    *,
    n: int,
    k: int,
    out: Path,
    temperature: float | None = None,
    model_fn=None,
    model_name: str | None = None,
) -> int:
    """Sinh các lượt còn thiếu cho seed 0..n-1, mỗi seed k lượt. Trả số dòng mới.

    model_fn(prompt, *, temperature, seed, run_idx) -> str. Mặc định gọi qwen.
    """
    if n < 1 or k < 1:
        raise SystemExit("--n và --k phải >= 1")
    cfg = load_config()
    temperature = float(cfg["temperature"] if temperature is None else temperature)
    if model_fn is None:
        model_fn = complete
        model_name = model_name or str(cfg["model"])
    else:
        model_name = model_name or "stub"

    out.parent.mkdir(parents=True, exist_ok=True)
    done = completed_keys(out)
    written = 0
    with out.open("a", encoding="utf-8", newline="\n") as fh:
        for seed in range(n):
            task = reset(seed)
            prompt = build_prompt(task)
            for run_idx in range(k):
                if (seed, run_idx) in done:
                    continue
                t0 = time.perf_counter()
                output = model_fn(prompt, temperature=temperature, seed=seed, run_idx=run_idx)
                elapsed = round(time.perf_counter() - t0, 3)
                if not isinstance(output, str):
                    raise SystemExit(f"model trả {type(output).__name__}, cần str")
                row = {
                    "task_id": task.task_id,
                    "seed": seed,
                    "run_idx": run_idx,
                    "model": model_name,
                    "temperature": temperature,
                    "prompt": prompt,
                    "output": output,
                    "ts": datetime.now().isoformat(timespec="seconds"),
                    "elapsed_s": elapsed,
                }
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                written += 1
                print(f"{task.task_id} run {run_idx}  {elapsed:.1f}s  +{written}", flush=True)
    return written


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Sinh data/raw.jsonl, chỉ thêm cuối file.")
    parser.add_argument("--n", type=int, default=10, help="Số task: seed 0..N-1")
    parser.add_argument("--k", type=int, default=4, help="Số lượt mỗi task")
    parser.add_argument("--out", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--temperature", type=float, default=None)
    args = parser.parse_args(argv)
    n_new = generate_runs(n=args.n, k=args.k, out=args.out, temperature=args.temperature)
    total = sum(1 for line in args.out.read_text(encoding="utf-8").splitlines() if line.strip())
    print(f"xong: thêm {n_new} dòng, tổng {total} dòng trong {args.out}")


if __name__ == "__main__":
    main()
