"""Template task theo tier (easy / medium / hard) và sinh dữ liệu DB theo seed.

Chủ file: Đoàn Sỹ Hưng. Đóng băng khi An sinh dữ liệu (plan.md, quy tắc 9).
v3 mở đóng băng một lần, chỉ đổi chữ (comment schema liệt kê giá trị; câu hỏi quý ghi rõ tháng).
Cách bốc ngẫu nhiên, tham số, gold_sql và dữ liệu DB không đổi so với v2.
Sau v3 thêm snapshot "C" chỉ để chấm (B + ca biên); prompt, gold_sql, snapshot A/B giữ nguyên.
Sinh ngẫu nhiên bằng random.Random(f"{seed}-A") / random.Random(f"{seed}-B"); không dùng hash().
"""
from __future__ import annotations

import random
import sqlite3
from typing import Callable

CITIES = ["Hà Nội", "Hồ Chí Minh", "Đà Nẵng", "Huế", "Cần Thơ"]
STATUSES = ["hoàn thành", "đã huỷ", "đang giao"]
PRODUCTS = {
    "đồ uống": ["Trà xanh", "Cà phê sữa", "Nước cam", "Sữa đậu nành", "Nước suối"],
    "bánh kẹo": ["Bánh quy", "Kẹo dừa", "Bánh đậu xanh", "Socola", "Bánh pía"],
    "gia vị": ["Nước mắm", "Hạt tiêu", "Muối tôm", "Tương ớt", "Bột ngọt"],
    "đồ gia dụng": ["Khăn tắm", "Bát sứ", "Đũa tre", "Chảo chống dính", "Ấm siêu tốc"],
}
CATEGORIES = list(PRODUCTS)
FAMILY = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi"]
GIVEN = ["An", "Bình", "Chi", "Dũng", "Giang", "Hà", "Khoa", "Lan", "Minh", "Nam", "Oanh", "Phúc"]


def _one_of(values: list[str]) -> str:
    return " | ".join(f"'{v}'" for v in values)


SCHEMA_SQL = f"""\
CREATE TABLE customers (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  city TEXT NOT NULL              -- {_one_of(CITIES)}
);
CREATE TABLE products (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  category TEXT NOT NULL,         -- {_one_of(CATEGORIES)}
  price INTEGER NOT NULL          -- nghìn đồng
);
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  order_date TEXT NOT NULL,       -- 'YYYY-MM-DD', năm 2025
  status TEXT NOT NULL            -- {_one_of(STATUSES)}
);
CREATE TABLE order_items (
  id INTEGER PRIMARY KEY,
  order_id INTEGER NOT NULL REFERENCES orders(id),
  product_id INTEGER NOT NULL REFERENCES products(id),
  quantity INTEGER NOT NULL
);"""

# Tỉ lệ chọn tier cho mỗi lần bốc. Chỉnh ở đây nếu pass rate quá cao hoặc quá thấp (trước T+60).
TIER_WEIGHTS = {"easy": 0.3, "medium": 0.4, "hard": 0.3}


def build_db(seed: int, snapshot: str) -> sqlite3.Connection:
    """DB in-memory mới, tất định theo (seed, snapshot).

    "A", "B": hai bộ dữ liệu ngẫu nhiên khác nhau, cùng schema.
    "C": dữ liệu của B cộng ca biên (_add_edge_cases). Không ảnh hưởng prompt hay gold_sql.
    """
    rng = random.Random(f"{seed}-{'B' if snapshot == 'C' else snapshot}")
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA_SQL)

    n_customers = rng.randint(8, 12)
    for cid in range(1, n_customers + 1):
        name = f"{rng.choice(FAMILY)} {rng.choice(GIVEN)}"
        conn.execute("INSERT INTO customers VALUES (?, ?, ?)", (cid, name, rng.choice(CITIES)))

    catalog = [(cat, name) for cat, names in PRODUCTS.items() for name in names]
    picked = rng.sample(catalog, rng.randint(10, 14))
    for pid, (cat, name) in enumerate(picked, start=1):
        conn.execute("INSERT INTO products VALUES (?, ?, ?, ?)", (pid, name, cat, rng.randint(5, 300)))

    item_id = 0
    for oid in range(1, rng.randint(25, 40) + 1):
        date = f"2025-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        status = rng.choices(STATUSES, weights=[0.6, 0.2, 0.2])[0]
        conn.execute("INSERT INTO orders VALUES (?, ?, ?, ?)",
                     (oid, rng.randint(1, n_customers), date, status))
        for pid in rng.sample(range(1, len(picked) + 1), rng.randint(1, 3)):
            item_id += 1
            conn.execute("INSERT INTO order_items VALUES (?, ?, ?, ?)",
                         (item_id, oid, pid, rng.randint(1, 5)))
    if snapshot == "C":
        _add_edge_cases(conn, n_customers)
    conn.commit()
    return conn


def _add_edge_cases(conn: sqlite3.Connection, n_customers: int) -> None:
    """Ca biên mà A và B có thể không có. Tìm ra từ data v3: s0026 dùng JOIN thường
    (bỏ khách chưa có đơn) vẫn PASS vì cả hai snapshot không có khách 0 đơn."""
    for i, city in enumerate(CITIES, start=1):
        conn.execute("INSERT INTO customers VALUES (?, ?, ?)",
                     (n_customers + i, f"Khách chưa mua {i}", city))


# Mỗi template: rng -> (question, gold_sql, ordered). gold_sql không có dấu ; cuối.
Template = Callable[[random.Random], "tuple[str, str, bool]"]


def _e_count_city(rng):
    city = rng.choice(CITIES)
    return (f"Có bao nhiêu khách hàng ở thành phố {city}? Trả về một số.",
            f"SELECT COUNT(*) FROM customers WHERE city = '{city}'", False)


def _e_products_cheaper(rng):
    cat, price = rng.choice(CATEGORIES), rng.choice([50, 100, 150, 200])
    return (f"Liệt kê tên các sản phẩm thuộc danh mục '{cat}' có giá dưới {price} nghìn đồng. "
            f"Trả về cột: tên sản phẩm.",
            f"SELECT name FROM products WHERE category = '{cat}' AND price < {price}", False)


def _e_count_status(rng):
    status, month = rng.choice(STATUSES), rng.randint(1, 12)
    return (f"Có bao nhiêu đơn hàng có trạng thái '{status}' được đặt trong tháng {month} năm 2025? "
            f"Trả về một số.",
            f"SELECT COUNT(*) FROM orders WHERE status = '{status}' "
            f"AND strftime('%m', order_date) = '{month:02d}'", False)


def _m_qty_by_category(rng):
    status = rng.choice(STATUSES)
    return (f"Tính tổng số lượng sản phẩm (cộng cột quantity) theo từng danh mục, chỉ tính các đơn hàng "
            f"có trạng thái '{status}'. Trả về cột: danh mục, tổng số lượng.",
            "SELECT p.category, SUM(oi.quantity) FROM order_items oi "
            "JOIN orders o ON o.id = oi.order_id JOIN products p ON p.id = oi.product_id "
            f"WHERE o.status = '{status}' GROUP BY p.category", False)


def _m_orders_per_customer(rng):
    city = rng.choice(CITIES)
    return (f"Mỗi khách hàng ở {city} có bao nhiêu đơn hàng (mọi trạng thái)? Kể cả khách chưa có đơn nào "
            f"(số đơn = 0). Trả về cột: tên khách hàng, số đơn.",
            "SELECT c.name, COUNT(o.id) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
            f"WHERE c.city = '{city}' GROUP BY c.id", False)


def _m_revenue_by_city(rng):
    q = rng.randint(1, 4)
    month_nums = range(3 * q - 2, 3 * q + 1)
    months = ", ".join(f"'{m:02d}'" for m in month_nums)
    in_words = ", ".join(str(m) for m in month_nums)
    return (f"Tính doanh thu (giá × số lượng, nghìn đồng) của từng thành phố trong quý {q} năm 2025 "
            f"(tháng {in_words}), "
            f"chỉ tính đơn hàng 'hoàn thành'. Trả về cột: thành phố, doanh thu.",
            "SELECT c.city, SUM(p.price * oi.quantity) FROM order_items oi "
            "JOIN orders o ON o.id = oi.order_id JOIN products p ON p.id = oi.product_id "
            "JOIN customers c ON c.id = o.customer_id "
            f"WHERE o.status = 'hoàn thành' AND strftime('%m', o.order_date) IN ({months}) "
            "GROUP BY c.city", False)


def _h_loyal_customers(rng):
    n = rng.randint(2, 4)
    return (f"Tìm các khách hàng có ít nhất {n} đơn hàng 'hoàn thành'. Trả về cột: tên khách hàng.",
            "SELECT c.name FROM customers c JOIN orders o ON o.customer_id = c.id "
            f"WHERE o.status = 'hoàn thành' GROUP BY c.id HAVING COUNT(*) >= {n}", False)


def _h_above_category_avg(rng):
    cat = rng.choice(CATEGORIES)
    return (f"Liệt kê các sản phẩm thuộc danh mục '{cat}' có giá cao hơn giá trung bình của chính danh mục "
            f"đó. Trả về cột: tên sản phẩm, giá.",
            "SELECT p.name, p.price FROM products p "
            f"WHERE p.category = '{cat}' AND p.price > "
            "(SELECT AVG(p2.price) FROM products p2 WHERE p2.category = p.category)", False)


def _h_top_spenders(rng):
    k = rng.randint(3, 5)
    return (f"Tìm {k} khách hàng chi tiêu nhiều nhất (tổng giá × số lượng, chỉ tính đơn 'hoàn thành'). "
            f"Trả về cột: tên khách hàng, tổng chi tiêu. Sắp xếp giảm dần theo tổng chi tiêu; "
            f"nếu bằng nhau thì theo id khách hàng tăng dần.",
            "SELECT c.name, SUM(p.price * oi.quantity) AS total FROM customers c "
            "JOIN orders o ON o.customer_id = c.id JOIN order_items oi ON oi.order_id = o.id "
            "JOIN products p ON p.id = oi.product_id WHERE o.status = 'hoàn thành' "
            f"GROUP BY c.id ORDER BY total DESC, c.id ASC LIMIT {k}", True)


TEMPLATES: dict[str, list[Template]] = {
    "easy": [_e_count_city, _e_products_cheaper, _e_count_status],
    "medium": [_m_qty_by_category, _m_orders_per_customer, _m_revenue_by_city],
    "hard": [_h_loyal_customers, _h_above_category_avg, _h_top_spenders],
}


def draft_task(seed: int, attempt: int) -> tuple[str, str, str, bool]:
    """Một bản nháp (tier, question, gold_sql, ordered). Chưa kiểm task có lành hay không."""
    rng = random.Random(f"{seed}-T{attempt}")
    tier = rng.choices(list(TIER_WEIGHTS), weights=list(TIER_WEIGHTS.values()))[0]
    question, gold_sql, ordered = rng.choice(TEMPLATES[tier])(rng)
    return tier, question, gold_sql, ordered
