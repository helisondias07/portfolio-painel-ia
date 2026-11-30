"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import demoMetrics from "./demo-metrics.json";
import demoAnswers from "./demo-answers.json";

type Metrics = {
  monthly: { month: string; revenue_cents: number; orders: number }[];
  top_products: { name: string; category: string; revenue_cents: number; units: number }[];
  ticket_cents: number;
  repeat_rate: number;
  category_conversion: { category: string; conversion: number }[];
  revenue_cents: number;
  orders: number;
  fictional: boolean;
};
type Answer = { answer: string; sql: string; params: unknown[]; engine: string };

const API = "http://127.0.0.1:8000/api";
const brl = (cents: number) => new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(cents / 100);
const pct = (value: number, digits = 2) => new Intl.NumberFormat("pt-BR", { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value);
const monthName = (month: string) => new Intl.DateTimeFormat("pt-BR", { month: "short" }).format(new Date(`${month}-15T12:00:00`));

function RevenueChart({ rows }: { rows: Metrics["monthly"] }) {
  const width = 620, height = 206, padX = 34, padY = 20;
  const max = Math.max(...rows.map((r) => r.revenue_cents), 1);
  const points = rows.map((row, i) => ({ x: padX + i * ((width - 2 * padX) / Math.max(rows.length - 1, 1)), y: height - padY - (row.revenue_cents / max) * (height - 2 * padY), row }));
  return <div className="chart-wrap"><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Faturamento mensal de junho a novembro">
    {[0, 1, 2, 3].map((i) => <line key={i} x1="28" x2={width - 16} y1={padY + i * ((height - 2 * padY) / 3)} y2={padY + i * ((height - 2 * padY) / 3)} className="grid-line" />)}
    <polygon points={`${points[0]?.x},${height - padY} ${points.map((p) => `${p.x},${p.y}`).join(" ")} ${points.at(-1)?.x},${height - padY}`} className="chart-area" />
    <polyline points={points.map((p) => `${p.x},${p.y}`).join(" ")} className="chart-line" />
    {points.map((p) => <g key={p.row.month}><circle cx={p.x} cy={p.y} r="4" className="chart-dot"/><text x={p.x} y={height - 2} textAnchor="middle" className="axis-label">{monthName(p.row.month)}</text></g>)}
  </svg></div>;
}

export default function Home() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [error, setError] = useState("");
  const [question, setQuestion] = useState("Quanto vendi de ghee em novembro?");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [asking, setAsking] = useState(false);
  const [demoMode, setDemoMode] = useState(false);

  useEffect(() => {
    if (!["localhost", "127.0.0.1"].includes(window.location.hostname)) {
      setMetrics(demoMetrics);
      setDemoMode(true);
      return;
    }
    fetch(`${API}/metrics`).then((r) => { if (!r.ok) throw new Error("API indisponível"); return r.json(); }).then(setMetrics).catch(() => { setMetrics(demoMetrics); setDemoMode(true); });
  }, []);

  const bestMonth = useMemo(() => metrics?.monthly.reduce((best, row) => row.revenue_cents > best.revenue_cents ? row : best, metrics.monthly[0]), [metrics]);
  const conversionMax = useMemo(() => Math.max(...(metrics?.category_conversion.map((row) => Number(row.conversion)) ?? [0.01]), 0.01), [metrics]);
  async function submit(event: FormEvent) {
    event.preventDefault();
    setAsking(true); setAnswer(null);
    try {
      if (demoMode) {
        const canned = demoAnswers[question.trim() as keyof typeof demoAnswers];
        setAnswer(canned ?? { answer: "Na demo online, teste uma das perguntas de exemplo sugeridas abaixo.", sql: "", params: [], engine: "demo-static-example" });
        return;
      }
      const response = await fetch(`${API}/ask`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }) });
      const body = await response.json();
      if (!response.ok) throw new Error(body.error || "Pergunta não reconhecida.");
      setAnswer(body);
    } catch (e) { setAnswer({ answer: e instanceof Error ? e.message : "Falha na consulta.", sql: "", params: [], engine: "" }); }
    finally { setAsking(false); }
  }

  return <main className="shell">
    <header className="topbar"><a className="brand" href="#"><span className="brand-mark">r</span><span>raiz<span className="brand-light">/insights</span></span></a><div className="top-meta"><span className="live-dot"/> Ambiente de demonstração <span className="avatar">HD</span></div></header>
    <div className="content">
      <div className="intro"><div><div className="eyebrow">COMMERCE INTELLIGENCE <span>•</span> JUN—NOV 2026</div><h1>Bom dia, Helison <span className="wave">✳</span></h1><p>Seis meses de dados da sua loja, em um só lugar.</p>{demoMode && <p className="notice">Demo estática · dados fictícios e respostas pré-geradas, sem LLM.</p>}</div><span className="fictional-tag">DADOS 100% FICTÍCIOS</span></div>
      {error && <div className="notice error" role="alert">{error}</div>}
      {!metrics && !error && <div className="notice" aria-live="polite">Carregando indicadores…</div>}
      {metrics && <>
        <section className="metric-grid" aria-label="Indicadores principais">
          <article className="metric-card primary"><div className="metric-heading"><span>Faturamento total</span><span className="icon">↗</span></div><strong>{brl(metrics.revenue_cents)}</strong><div className="metric-foot">junho a novembro de 2026</div></article>
          <article className="metric-card"><div className="metric-heading"><span>Ticket médio</span><span className="icon">◉</span></div><strong>{brl(metrics.ticket_cents)}</strong><div className="metric-foot">por pedido pago</div></article>
          <article className="metric-card"><div className="metric-heading"><span>Clientes que voltaram</span><span className="icon">↻</span></div><strong>{pct(Number(metrics.repeat_rate), 1)}<small>%</small></strong><div className="metric-foot">taxa de recompra</div></article>
        </section>
        <section className="main-grid">
          <article className="panel revenue-panel"><div className="panel-head"><div><div className="panel-kicker">VISÃO GERAL</div><h2>Receita ao longo do tempo</h2></div><span className="period-chip">Últimos 6 meses⌄</span></div><RevenueChart rows={metrics.monthly}/><div className="chart-caption"><span><i/> Faturamento mensal</span><span>Pico: <b>{bestMonth ? monthName(bestMonth.month) : "—"} · {bestMonth ? brl(bestMonth.revenue_cents) : "—"}</b></span></div></article>
          <article className="panel top-panel"><div className="panel-head"><div><div className="panel-kicker">O QUE VENDE</div><h2>Produtos em destaque</h2></div><span className="small-link">por receita</span></div><div className="product-list">{metrics.top_products.slice(0, 5).map((p, i) => <div className="product-row" key={p.name}><span className={`rank rank-${i + 1}`}>{String(i + 1).padStart(2, "0")}</span><div className="product-info"><b>{p.name}</b><span>{p.category} · {p.units} un.</span></div><strong>{brl(p.revenue_cents)}</strong></div>)}</div></article>
          <article className="panel category-panel"><div className="panel-head"><div><div className="panel-kicker">AQUISIÇÃO</div><h2>Conversão por categoria</h2></div><span className="small-link">pedidos / sessões</span></div><div className="category-list">{metrics.category_conversion.map((row) => <div className="category-row" key={row.category}><div className="category-top"><span>{row.category}</span><b>{pct(Number(row.conversion))}%</b></div><div className="track"><span style={{ width: `${Number(row.conversion) / conversionMax * 100}%` }}/></div></div>)}</div></article>
          <article className="panel ask-panel"><div className="ask-orb">✳</div><div className="panel-kicker">PERGUNTE AOS SEUS DADOS</div><h2>Curiosidade também é estratégia.</h2><p>Escreva em português. O agente gera SQL de leitura e consulta o banco demonstrativo.</p><form onSubmit={submit} className="ask-form"><input aria-label="Pergunte sobre as vendas" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ex.: quanto vendi de ghee em novembro?"/><button disabled={asking || !question.trim()}>{asking ? "Consultando…" : "Perguntar"}<span>↗</span></button></form>{answer && <div className="answer" aria-live="polite"><b>{answer.answer}</b>{answer.engine && <span className="answer-engine">{answer.engine === "baseline" ? "Baseline · regras locais" : answer.engine === "demo-static-example" ? "Demo estática · resposta pré-gerada (sem LLM)" : "Qwen 2.5 Coder · local"}</span>}{answer.sql && <details><summary>{demoMode ? "SQL da resposta de exemplo" : "Ver SQL gerada"}</summary><code>{answer.sql}</code><small>Parâmetros: {JSON.stringify(answer.params)}</small></details>}</div>}<div className="suggestions"><span>Tente:</span><button onClick={() => setQuestion("Quanto vendi de ghee em novembro?")}>vendas de ghee</button><button onClick={() => setQuestion("Qual a taxa de recompra?")}>taxa de recompra</button></div></article>
        </section>
      </>}
      <footer><span>raiz/insights <span className="footer-dot">·</span> Portfólio de dados & IA</span><span>SQLite local <span className="footer-dot">·</span> Sem dados reais</span></footer>
    </div>
  </main>;
}
