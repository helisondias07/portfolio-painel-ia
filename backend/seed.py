"""Build a deterministic, clearly fictional six-month natural-goods store."""
from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / "data" / "commerce.sqlite"
START = date(2026, 6, 1)
END = date(2026, 11, 30)
SEED = 731905

PRODUCTS = [
    ("Ghee tradicional 300g", "Mercearia"), ("Ghee com sal 300g", "Mercearia"),
    ("Óleo de coco extra virgem 500ml", "Mercearia"), ("Azeite extravirgem 500ml", "Mercearia"),
    ("Mel silvestre 300g", "Mercearia"), ("Mel de flor de laranjeira 300g", "Mercearia"),
    ("Pasta de amendoim integral 500g", "Mercearia"), ("Tahine integral 250g", "Mercearia"),
    ("Granola artesanal 300g", "Mercearia"), ("Cacau em pó orgânico 200g", "Mercearia"),
    ("Chá verde orgânico 30g", "Chás"), ("Chá de camomila 20g", "Chás"),
    ("Chá de hibisco 40g", "Chás"), ("Matcha cerimonial 30g", "Chás"),
    ("Infusão de capim-limão 25g", "Chás"), ("Café especial em grãos 250g", "Chás"),
    ("Blend chai orgânico 80g", "Chás"), ("Erva-mate tostada 250g", "Chás"),
    ("Sabonete de lavanda 90g", "Cuidados naturais"), ("Sabonete de argila verde 90g", "Cuidados naturais"),
    ("Óleo essencial de lavanda 10ml", "Cuidados naturais"), ("Óleo essencial de tea tree 10ml", "Cuidados naturais"),
    ("Hidratante corporal de calêndula 200ml", "Cuidados naturais"), ("Bálsamo labial de manteiga de cacau", "Cuidados naturais"),
    ("Desodorante natural cítrico 60g", "Cuidados naturais"), ("Shampoo sólido de alecrim 80g", "Cuidados naturais"),
    ("Condicionador sólido de murumuru 70g", "Cuidados naturais"), ("Escova de bambu", "Cuidados naturais"),
    ("Farinha de amêndoas 200g", "Despensa"), ("Quinoa em grãos 250g", "Despensa"),
    ("Lentilha vermelha 250g", "Despensa"), ("Arroz negro 250g", "Despensa"),
    ("Sementes de chia 150g", "Despensa"), ("Linhaça dourada 200g", "Despensa"),
    ("Vinagre de maçã vivo 500ml", "Despensa"), ("Sal rosa moído 500g", "Despensa"),
    ("Mix de castanhas 200g", "Despensa"), ("Cúrcuma em pó 100g", "Despensa"),
    ("Canela do ceilão 50g", "Despensa"), ("Manteiga de cacau pura 100g", "Cuidados naturais"),
]


def build() -> dict[str, int]:
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    rng = random.Random(SEED)
    db = sqlite3.connect(DB)
    db.executescript("""
      PRAGMA foreign_keys=ON;
      CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, price_cents INTEGER NOT NULL);
      CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL);
      CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), ordered_at TEXT NOT NULL, status TEXT NOT NULL, fictional INTEGER NOT NULL DEFAULT 1);
      CREATE TABLE order_items(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id), product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL, unit_price_cents INTEGER NOT NULL);
      CREATE TABLE category_visits(id INTEGER PRIMARY KEY, category TEXT NOT NULL, visited_on TEXT NOT NULL, sessions INTEGER NOT NULL);
      CREATE INDEX idx_orders_date ON orders(ordered_at);
      CREATE INDEX idx_items_order ON order_items(order_id);
      CREATE INDEX idx_products_name ON products(name);
    """)
    product_rows = []
    for index, (name, category) in enumerate(PRODUCTS, 1):
        base = 1390 + ((index * 739) % 9500)
        product_rows.append((index, name, category, base))
    db.executemany("INSERT INTO products VALUES(?,?,?,?)", product_rows)
    customers = [(i, f"Cliente demonstração {i:04d}", f"cliente{i:04d}@example.test", (START - timedelta(days=rng.randint(0, 280))).isoformat()) for i in range(1, 701)]
    db.executemany("INSERT INTO customers VALUES(?,?,?,?)", customers)
    orders, items = [], []
    product_weights = [max(1, 45 - (i % 9) * 4) for i in range(len(PRODUCTS))]
    for order_id in range(1, 2001):
        day = START + timedelta(days=rng.randrange((END - START).days + 1))
        customer_id = rng.choices(range(1, 701), weights=[4 if i < 180 else 1 for i in range(1, 701)], k=1)[0]
        orders.append((order_id, customer_id, day.isoformat(), "pago", 1))
        count = rng.choices([1, 2, 3], weights=[58, 34, 8], k=1)[0]
        chosen = rng.choices(range(1, 41), weights=product_weights, k=count)
        for product_id in chosen:
            qty = rng.choices([1, 2, 3], weights=[85, 13, 2], k=1)[0]
            unit_price = product_rows[product_id - 1][3]
            items.append((len(items) + 1, order_id, product_id, qty, unit_price))
    db.executemany("INSERT INTO orders VALUES(?,?,?,?,?)", orders)
    db.executemany("INSERT INTO order_items VALUES(?,?,?,?,?)", items)
    categories = sorted({category for _, category in PRODUCTS})
    visits = []
    for offset in range((END - START).days + 1):
        day = START + timedelta(days=offset)
        for index, category in enumerate(categories):
            visits.append((category, day.isoformat(), rng.randint(240, 780) + index * 35))
    db.executemany("INSERT INTO category_visits(category,visited_on,sessions) VALUES(?,?,?)", visits)
    db.commit()
    counts = {table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in ("orders", "products", "customers", "order_items", "category_visits")}
    db.close()
    return counts


if __name__ == "__main__":
    print(build())
