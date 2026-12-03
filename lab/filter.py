"""Chấm lại data/raw.jsonl bằng verify, ghi kept.jsonl, rejected.jsonl, stats.json.

Chủ file: Phạm Thanh An.
Tham số: --in data/raw.jsonl --out <thư mục> (mặc định data/). Hưng chạy với --out out_local.
Dựng lại prompt từ reset(seed); khác prompt đã lưu thì dừng và báo lỗi.
"""
