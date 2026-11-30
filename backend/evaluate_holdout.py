"""Unseen Qwen-only holdout: 20 questions, with expected values from gold SQL."""
from __future__ import annotations

import json
import sqlite3
import statistics
import time
from pathlib import Path

from .seed import DB, build
from .server import ask

CASES = [
    ("No último mês completo da base, qual foi o faturamento?", "SELECT SUM(i.quantity*i.unit_price_cents) FROM orders o JOIN order_items i ON i.order_id=o.id WHERE o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01' AND o.status='pago'"),
    ("Compare a receita mês a mês nos dois últimos meses fechados.", "SELECT strftime('%Y-%m',o.ordered_at),SUM(i.quantity*i.unit_price_cents) FROM orders o JOIN order_items i ON i.order_id=o.id WHERE o.ordered_at>='2026-10-01' AND o.ordered_at<'2026-12-01' AND o.status='pago' GROUP BY 1 ORDER BY 1"),
    ("Quanto entrou com chás entre junho e novembro, inclusive?", "SELECT SUM(i.quantity*i.unit_price_cents) FROM orders o JOIN order_items i ON i.order_id=o.id JOIN products p ON p.id=i.product_id WHERE p.category='Chás' AND o.status='pago' AND o.ordered_at>='2026-06-01' AND o.ordered_at<'2026-12-01'"),
    ("Quantas unidades da família ghee saíram durante todo o histórico?", "SELECT SUM(i.quantity) FROM order_items i JOIN orders o ON o.id=i.order_id JOIN products p ON p.id=i.product_id WHERE lower(p.name) LIKE '%ghee%' AND o.status='pago'"),
    ("Qual foi o valor médio por compra em outubro?", "SELECT ROUND(1.0*SUM(i.quantity*i.unit_price_cents)/COUNT(DISTINCT o.id)) FROM orders o JOIN order_items i ON i.order_id=o.id WHERE o.status='pago' AND o.ordered_at>='2026-10-01' AND o.ordered_at<'2026-11-01'"),
    ("Qual o gasto médio por pedido pago considerando os seis meses?", "SELECT ROUND(1.0*SUM(i.quantity*i.unit_price_cents)/COUNT(DISTINCT o.id)) FROM orders o JOIN order_items i ON i.order_id=o.id WHERE o.status='pago'"),
    ("Quantos pedidos pagos foram feitos em outubro e novembro juntos?", "SELECT COUNT(DISTINCT id) FROM orders WHERE status='pago' AND ordered_at>='2026-10-01' AND ordered_at<'2026-12-01'"),
    ("Em novembro, qual item teve mais unidades compradas?", "SELECT p.name,SUM(i.quantity) FROM orders o JOIN order_items i ON i.order_id=o.id JOIN products p ON p.id=i.product_id WHERE o.status='pago' AND o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01' GROUP BY p.id ORDER BY SUM(i.quantity) DESC LIMIT 1"),
    ("Liste os cinco produtos que mais arrecadaram no período inteiro.", "SELECT p.name,SUM(i.quantity*i.unit_price_cents) FROM order_items i JOIN products p ON p.id=i.product_id JOIN orders o ON o.id=i.order_id WHERE o.status='pago' GROUP BY p.id ORDER BY 2 DESC LIMIT 5"),
    ("Qual categoria apareceu no maior número de pedidos distintos?", "SELECT p.category,COUNT(DISTINCT o.id) FROM orders o JOIN order_items i ON i.order_id=o.id JOIN products p ON p.id=i.product_id WHERE o.status='pago' GROUP BY p.category ORDER BY 2 DESC LIMIT 1"),
    ("De todos os clientes que compraram, que porcentagem voltou a comprar?", "SELECT ROUND(100.0*SUM(CASE WHEN n>=2 THEN 1 ELSE 0 END)/COUNT(*),2) FROM (SELECT customer_id,COUNT(*) n FROM orders WHERE status='pago' GROUP BY customer_id)"),
    ("Quantas pessoas fizeram pelo menos duas compras pagas?", "SELECT COUNT(*) FROM (SELECT customer_id,COUNT(*) n FROM orders WHERE status='pago' GROUP BY customer_id HAVING n>=2)"),
    ("Qual percentual de conversão geral da categoria Mercearia no intervalo todo?", "SELECT ROUND(100.0*(SELECT COUNT(DISTINCT o.id) FROM orders o JOIN order_items i ON i.order_id=o.id JOIN products p ON p.id=i.product_id WHERE p.category='Mercearia' AND o.status='pago')/(SELECT SUM(sessions) FROM category_visits WHERE category='Mercearia'),2)"),
    ("Entre as categorias, qual tem a conversão mais alta?", "SELECT v.category,ROUND(100.0*COALESCE(o.orders,0)/v.sessions,2) FROM (SELECT category,SUM(sessions) sessions FROM category_visits GROUP BY category) v LEFT JOIN (SELECT p.category,COUNT(DISTINCT o.id) orders FROM orders o JOIN order_items i ON i.order_id=o.id JOIN products p ON p.id=i.product_id WHERE o.status='pago' GROUP BY p.category) o ON o.category=v.category ORDER BY 2 DESC LIMIT 1"),
    ("Para novembro, traga em uma resposta a receita e a quantidade de pedidos pagos.", "SELECT SUM(i.quantity*i.unit_price_cents),COUNT(DISTINCT o.id) FROM orders o JOIN order_items i ON i.order_id=o.id WHERE o.status='pago' AND o.ordered_at>='2026-11-01' AND o.ordered_at<'2026-12-01'"),
    ("Quantas opções de ghee existem no catálogo?", "SELECT COUNT(*) FROM products WHERE lower(name) LIKE '%ghee%'"),
    ("Qual é o preço médio cadastrado dos itens de cuidados naturais?", "SELECT ROUND(AVG(price_cents)) FROM products WHERE category='Cuidados naturais'"),
    ("Mostre o total de sessões por categoria ao longo da base.", "SELECT category,SUM(sessions) FROM category_visits GROUP BY category ORDER BY category"),
    ("Quais são os três campeões de faturamento sem limitar por mês?", "SELECT p.name,SUM(i.quantity*i.unit_price_cents) FROM order_items i JOIN products p ON p.id=i.product_id JOIN orders o ON o.id=i.order_id WHERE o.status='pago' GROUP BY p.id ORDER BY 2 DESC LIMIT 3"),
    ("Faça uma previsão de faturamento para dezembro de 2026.", None),
]


def same(actual, expected) -> bool:
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        try:
            return abs(float(actual) - float(expected)) <= (0.02 if isinstance(expected, float) else 0.5)
        except (TypeError, ValueError):
            return False
    return actual == expected


def run() -> dict:
    if not DB.exists():
        build()
    db = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    details, latencies = [], []
    try:
        for question, gold_sql in CASES:
            started = time.perf_counter()
            expected = None
            error = ""
            result = None
            try:
                if gold_sql:
                    expected = [list(row) for row in db.execute(gold_sql).fetchall()]
                result = ask(question, mode="llm")
            except (RuntimeError, ValueError, sqlite3.Error) as failure:
                error = str(failure)
            elapsed = (time.perf_counter() - started) * 1000
            latencies.append(elapsed)
            refused_expected = gold_sql is None
            refused_actual = bool(result and result.get("refused"))
            actual = [list(row.values()) for row in (result or {}).get("rows", [])]
            if refused_expected:
                correct = refused_actual
            else:
                expected_rows = expected or []
                correct = len(actual) == len(expected_rows) and all(
                    len(a) == len(e) and all(same(av, ev) for av, ev in zip(a, e))
                    for a, e in zip(actual, expected_rows)
                )
            details.append({"question": question, "expected": expected, "actual": actual,
                            "expected_refusal": refused_expected, "refused": refused_actual,
                            "correct": correct, "ms": round(elapsed, 2),
                            "sql": (result or {}).get("sql", ""), "answer": (result or {}).get("answer", ""),
                            "error": error})
    finally:
        db.close()
    correct = sum(bool(item["correct"]) for item in details)
    report = {"mode": "llm", "model": "qwen2.5-coder:7b", "set": "unseen-holdout", "questions": len(CASES),
              "correct": correct, "accuracy_pct": round(100 * correct / len(CASES), 2),
              "mean_latency_ms": round(statistics.mean(latencies), 2), "results": details}
    root = Path(__file__).resolve().parents[1]
    (root / "evaluation-holdout-llm.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, ensure_ascii=False))
    return report


if __name__ == "__main__":
    run()
