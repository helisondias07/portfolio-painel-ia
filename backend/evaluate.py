"""30-query golden-set evaluation for the local Portuguese SQL agent."""
from __future__ import annotations

import json
import argparse
import sqlite3
import statistics
import time
from pathlib import Path

from .seed import DB, build
from .server import ask

QUESTIONS = [
    ("Quanto vendi de ghee em novembro?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM order_items oi JOIN orders o ON o.id=oi.order_id JOIN products p ON p.id=oi.product_id WHERE p.name LIKE '%ghee%' AND o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01'"),
    ("Quanto vendi de Ghee tradicional 300g em outubro?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM order_items oi JOIN orders o ON o.id=oi.order_id WHERE oi.product_id=1 AND o.ordered_at>='2026-10-01' AND o.ordered_at<'2026-11-01'"),
    ("Qual foi a receita de Ghee com sal 300g em setembro?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM order_items oi JOIN orders o ON o.id=oi.order_id WHERE oi.product_id=2 AND o.ordered_at>='2026-09-01' AND o.ordered_at<'2026-10-01'"),
    ("Quanto faturou o Chá verde orgânico 30g em agosto?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM order_items oi JOIN orders o ON o.id=oi.order_id WHERE oi.product_id=11 AND o.ordered_at>='2026-08-01' AND o.ordered_at<'2026-09-01'"),
    ("Vendas de Mel silvestre 300g em julho", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM order_items oi JOIN orders o ON o.id=oi.order_id WHERE oi.product_id=5 AND o.ordered_at>='2026-07-01' AND o.ordered_at<'2026-08-01'"),
    ("Receita de Matcha cerimonial 30g em junho", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM order_items oi JOIN orders o ON o.id=oi.order_id WHERE oi.product_id=14 AND o.ordered_at>='2026-06-01' AND o.ordered_at<'2026-07-01'"),
    ("Qual o faturamento em novembro?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM orders o JOIN order_items oi ON oi.order_id=o.id WHERE o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01'"),
    ("Quanto foi vendido em outubro?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM orders o JOIN order_items oi ON oi.order_id=o.id WHERE o.ordered_at>='2026-10-01' AND o.ordered_at<'2026-11-01'"),
    ("Faturamento de setembro", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM orders o JOIN order_items oi ON oi.order_id=o.id WHERE o.ordered_at>='2026-09-01' AND o.ordered_at<'2026-10-01'"),
    ("Qual receita em agosto?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM orders o JOIN order_items oi ON oi.order_id=o.id WHERE o.ordered_at>='2026-08-01' AND o.ordered_at<'2026-09-01'"),
    ("Quanto faturamos em julho?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM orders o JOIN order_items oi ON oi.order_id=o.id WHERE o.ordered_at>='2026-07-01' AND o.ordered_at<'2026-08-01'"),
    ("Total vendido em junho", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM orders o JOIN order_items oi ON oi.order_id=o.id WHERE o.ordered_at>='2026-06-01' AND o.ordered_at<'2026-07-01'"),
    ("Qual foi o ticket médio em novembro?", "SELECT ROUND(1.0*SUM(oi.quantity*oi.unit_price_cents)/COUNT(DISTINCT o.id)) FROM orders o JOIN order_items oi ON oi.order_id=o.id WHERE o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01'"),
    ("Ticket médio em outubro", "SELECT ROUND(1.0*SUM(oi.quantity*oi.unit_price_cents)/COUNT(DISTINCT o.id)) FROM orders o JOIN order_items oi ON oi.order_id=o.id WHERE o.ordered_at>='2026-10-01' AND o.ordered_at<'2026-11-01'"),
    ("Qual o ticket medio de setembro?", "SELECT ROUND(1.0*SUM(oi.quantity*oi.unit_price_cents)/COUNT(DISTINCT o.id)) FROM orders o JOIN order_items oi ON oi.order_id=o.id WHERE o.ordered_at>='2026-09-01' AND o.ordered_at<'2026-10-01'"),
    ("Quantos pedidos tivemos em novembro?", "SELECT COUNT(*) FROM orders WHERE ordered_at>='2026-11-01' AND ordered_at<'2026-12-01'"),
    ("Número de pedidos em outubro", "SELECT COUNT(*) FROM orders WHERE ordered_at>='2026-10-01' AND ordered_at<'2026-11-01'"),
    ("Quantos pedidos em setembro?", "SELECT COUNT(*) FROM orders WHERE ordered_at>='2026-09-01' AND ordered_at<'2026-10-01'"),
    ("Qual a taxa de recompra?", "SELECT COUNT(*) FROM (SELECT customer_id,COUNT(*) n FROM orders GROUP BY customer_id HAVING n>=2)"),
    ("Qual percentual de clientes recorrentes?", "SELECT COUNT(*) FROM (SELECT customer_id,COUNT(*) n FROM orders GROUP BY customer_id HAVING n>=2)"),
    ("Conversão da categoria Mercearia", "SELECT SUM(sessions) FROM category_visits WHERE category='Mercearia'"),
    ("Qual a conversão em Chás?", "SELECT SUM(sessions) FROM category_visits WHERE category='Chás'"),
    ("Taxa de conversão de Despensa", "SELECT SUM(sessions) FROM category_visits WHERE category='Despensa'"),
    ("Quanto vendeu a categoria Cuidados naturais em novembro?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM order_items oi JOIN orders o ON o.id=oi.order_id JOIN products p ON p.id=oi.product_id WHERE p.category='Cuidados naturais' AND o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01'"),
    ("Qual foi o produto mais vendido em novembro?", "SELECT p.name FROM order_items oi JOIN orders o ON o.id=oi.order_id JOIN products p ON p.id=oi.product_id WHERE o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01' GROUP BY p.id ORDER BY SUM(oi.quantity) DESC LIMIT 1"),
    ("Qual produto liderou em outubro?", "SELECT p.name FROM order_items oi JOIN orders o ON o.id=oi.order_id JOIN products p ON p.id=oi.product_id WHERE o.ordered_at>='2026-10-01' AND o.ordered_at<'2026-11-01' GROUP BY p.id ORDER BY SUM(oi.quantity*oi.unit_price_cents) DESC LIMIT 1"),
    ("Quantas unidades de Ghee tradicional 300g vendemos em novembro?", "SELECT SUM(oi.quantity) FROM order_items oi JOIN orders o ON o.id=oi.order_id WHERE oi.product_id=1 AND o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01'"),
    ("Quantas unidades de Chá verde orgânico 30g em outubro?", "SELECT SUM(oi.quantity) FROM order_items oi JOIN orders o ON o.id=oi.order_id WHERE oi.product_id=11 AND o.ordered_at>='2026-10-01' AND o.ordered_at<'2026-11-01'"),
    ("Qual o faturamento total do período?", "SELECT SUM(oi.quantity*oi.unit_price_cents) FROM orders o JOIN order_items oi ON oi.order_id=o.id"),
    ("Qual o top produto de todo o período?", "SELECT p.name FROM order_items oi JOIN products p ON p.id=oi.product_id GROUP BY p.id ORDER BY SUM(oi.quantity*oi.unit_price_cents) DESC LIMIT 1"),
]


def gold_value(db: sqlite3.Connection, sql: str):
    # Some questions validate percentages; calculate them with their metric SQL.
    if sql.startswith("SELECT COUNT(*) FROM (SELECT customer_id"):
        return db.execute("SELECT ROUND(100.0*COUNT(*) FILTER(WHERE n>=2)/COUNT(*),2) FROM (SELECT customer_id,COUNT(*) n FROM orders GROUP BY customer_id)").fetchone()[0]
    if sql.startswith("SELECT SUM(sessions)"):
        category = sql.split("category='")[1].split("'")[0]
        sessions = db.execute(sql).fetchone()[0]
        orders = db.execute("SELECT COUNT(DISTINCT o.id) FROM orders o JOIN order_items i ON i.order_id=o.id JOIN products p ON p.id=i.product_id WHERE p.category=?", [category]).fetchone()[0]
        return round(orders * 100 / sessions, 2)
    return db.execute(sql).fetchone()[0]


def agent_value(result: dict):
    value = result["value"]
    if "name" in value:
        return value["name"]
    if result["engine"] == "baseline":
        return value.get("value")
    return next(iter(value.values()), None)


def run_mode(mode: str) -> dict:
    if not DB.exists():
        build()
    db = sqlite3.connect(DB)
    details, times, correct = [], [], 0
    for question, gold_sql in QUESTIONS:
        started = time.perf_counter()
        predicted = None
        error = ""
        try:
            predicted = ask(question, mode)
        except (RuntimeError, ValueError, sqlite3.Error) as failure:
            error = str(failure)
        elapsed = (time.perf_counter() - started) * 1000
        times.append(elapsed)
        expected = gold_value(db, gold_sql)
        actual = agent_value(predicted) if predicted else None
        # The query interface formats currency in cents and selected rates as percentages.
        if "COUNT(DISTINCT o.id)" in gold_sql:
            actual = round(actual) if actual is not None else 0
            expected = round(expected) if expected is not None else 0
        elif any(key in gold_sql for key in ("quantity*unit_price_cents",)):
            actual = round(actual) if actual is not None else 0
            expected = round(expected) if expected is not None else 0
        elif "COUNT(*)" in gold_sql and "FROM orders" in gold_sql and "FROM (" not in gold_sql:
            actual = int(actual or 0)
        if isinstance(expected, (int, float)):
            try:
                tolerance = 0.02 if isinstance(expected, float) else 0.5
                ok = actual is not None and abs(float(actual) - float(expected)) <= tolerance
            except (ValueError, TypeError):
                ok = False
        else:
            ok = actual == expected
        correct += ok
        details.append({"question": question, "expected": expected, "actual": actual, "correct": ok, "ms": round(elapsed, 2), "sql": predicted["sql"] if predicted else "", "params": predicted.get("params", []) if predicted else [], "answer": predicted["answer"] if predicted else "", "attempts": predicted.get("attempts", 1) if predicted else 1, "error": error})
    db.close()
    report = {"mode": mode, "questions": len(QUESTIONS), "correct": correct, "accuracy_pct": round(correct * 100 / len(QUESTIONS), 2), "mean_latency_ms": round(statistics.mean(times), 2), "results": details}
    out = Path(__file__).resolve().parents[1] / f"evaluation-{mode}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true", help="Executa somente o agente de regras")
    parser.add_argument("--model", action="store_true", help="Executa somente o agente Qwen local")
    args = parser.parse_args()
    modes = ["baseline"] if args.baseline else ["llm"] if args.model else ["baseline", "llm"]
    reports = {mode: run_mode(mode) for mode in modes}
    root = Path(__file__).resolve().parents[1]
    summary = {"dataset": "seed fictício 731905; 2.000 pedidos; junho–novembro de 2026", "modes": {mode: {k: value for k, value in report.items() if k != "results"} for mode, report in reports.items()}, "results": {mode: report["results"] for mode, report in reports.items()}}
    (root / "evaluation.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary["modes"], ensure_ascii=False))
