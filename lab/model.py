"""Gọi model (qwen qua Ollama) và dựng prompt từ Task.

Chủ file: Phạm Thanh An.
Tên model, nhiệt độ và URL đọc từ lab/config.json (OLLAMA_MODEL / OLLAMA_BASE_URL ghi đè).
API kiểu OpenAI: POST {base_url}/chat/completions. Không dùng thư viện ngoài urllib.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from env import Task

CONFIG_PATH = Path(__file__).with_name("config.json")

DEFAULTS = {
    "model": "qwen3.5:4b",
    "base_url": "http://127.0.0.1:11434/v1",
    "temperature": 0.8,
    "timeout_s": 180,
    "think": False,
    "model_seed_base": 19,
}

_THINK_PAIR = re.compile(r"<think>.*?</think>", re.S | re.I)
_THINK_OPEN = re.compile(r"<think>.*", re.S | re.I)


def load_config() -> dict:
    cfg = dict(DEFAULTS)
    if CONFIG_PATH.exists():
        cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
    if os.environ.get("OLLAMA_MODEL"):
        cfg["model"] = os.environ["OLLAMA_MODEL"]
    if os.environ.get("OLLAMA_BASE_URL"):
        cfg["base_url"] = os.environ["OLLAMA_BASE_URL"]
    return cfg


def strip_thinking(text: str) -> str:
    """Bỏ khối thinking của qwen trước khi chấm. Verifier cũng bỏ các khối này."""
    if not text:
        return ""
    text = _THINK_PAIR.sub("", text)
    text = _THINK_OPEN.sub("", text)
    return text.strip()


def build_prompt(task: Task) -> str:
    """Schema + câu hỏi + quy định một khối SQL. Không chứa gold_sql.

    Cùng một Task thì cùng một chuỗi, để filter.py đối chiếu với prompt đã lưu.
    """
    if task.ordered:
        order_rule = "Câu hỏi này tính cả thứ tự hàng: câu SQL phải có ORDER BY đúng yêu cầu.\n"
    else:
        order_rule = "Thứ tự hàng không tính vào đáp án.\n"
    return (
        "Bạn viết một câu SQL cho SQLite.\n"
        "Chỉ trả lời bằng đúng một khối mã, không giải thích, không chữ nào bên ngoài khối:\n"
        "```sql\n"
        "SELECT ...\n"
        "```\n"
        "Quy định:\n"
        "- Đúng một câu lệnh SELECT, hoặc WITH ... SELECT.\n"
        "- Không INSERT, UPDATE, DELETE, DROP, PRAGMA, ATTACH.\n"
        "- Không viết nhiều câu lệnh. Không viết khối SQL thứ hai.\n"
        "- Chỉ dùng bảng và cột có trong schema. Giá sản phẩm là nghìn đồng.\n"
        "- Alias chỉ dùng chữ a–z, số và dấu gạch dưới (ví dụ doanh_thu), hoặc không đặt alias. "
        "Giá trị chuỗi trong điều kiện giữ nguyên có dấu như trong câu hỏi và schema. "
        "Thứ tự cột đúng như câu hỏi.\n"
        f"{order_rule}"
        "Schema:\n"
        f"{task.schema_sql}\n"
        "\n"
        f"Câu hỏi: {task.question}\n"
    )


def model_seed(task_seed: int, run_idx: int, cfg: dict | None = None) -> int:
    """Seed lấy mẫu của Ollama, tất định theo (seed task, run_idx)."""
    cfg = load_config() if cfg is None else cfg
    return int(cfg["model_seed_base"]) + int(task_seed) * 1000 + int(run_idx)


def _post(url: str, payload: dict, timeout: float) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama HTTP {e.code}: {detail}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(
            f"Không gọi được Ollama tại {url}. Kiểm tra `ollama serve`. ({e.reason})") from e


def _content(body: dict) -> str:
    try:
        message = body["choices"][0]["message"]
    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(f"Phản hồi Ollama không có choices[0].message: {body!r}") from e
    # Chỉ lấy content. Trường reasoning/thinking không phải câu trả lời đem chấm.
    return message.get("content") or ""


def complete(prompt: str, *, temperature: float, seed: int, run_idx: int) -> str:
    """Một lượt sinh. Trả phần trả lời đã cắt thinking (có thể rỗng)."""
    cfg = load_config()
    url = str(cfg["base_url"]).rstrip("/") + "/chat/completions"
    think = bool(cfg.get("think", False))
    payload = {
        "model": cfg["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "stream": False,
        "think": think,
        "seed": model_seed(seed, run_idx, cfg),
    }
    # API OpenAI của Ollama bỏ qua think=false: qwen vẫn viết reasoning (~2500 token, ~1 phút).
    # reasoning_effort=none tắt hẳn. Đo trên qwen3.5:4b: 77s còn reasoning, 0.5s khi none.
    if not think:
        payload["reasoning_effort"] = "none"
    # Không fallback khi HTTP 400: bỏ seed/think/reasoning_effort rồi gọi lại sẽ làm
    # lượt đó không tái lập được và có thể bật lại thinking, mà raw.jsonl không ghi điều đó.
    body = _post(url, payload, float(cfg["timeout_s"]))
    return strip_thinking(_content(body))
