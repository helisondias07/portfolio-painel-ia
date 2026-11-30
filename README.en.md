# Raiz / Insights — e-commerce dashboard + SQL agent

> A portfolio demo for AI Automation, Data Analyst, and FDE roles. **All orders, customers, sessions, and products in this project are fictional.** Do not use it for business decisions.

> **Live demo:** [raiz/insights on Vercel](https://portfolio-painel-ia.vercel.app) · the public version labels its fictional metrics and uses pre-generated chat answers, with no LLM.

## Problem

Operations teams need to track revenue, average order value, products, repeat purchases, and category conversion without relying on manual reports. This MVP creates a reproducible synthetic store, loads it into SQLite, and provides a local dashboard where Portuguese questions become parameterized, read-only SQL queries.

## Architecture

```mermaid
flowchart LR
  Seed[Deterministic Python seed] --> SQLite[(Local SQLite)]
  SQLite --> API[Python API · read-only queries]
  API --> Agent[Qwen 2.5 Coder · local SQL]
  Agent --> Ollama[Ollama · local RTX 3060]
  API --> Dashboard[Next.js · dashboard and SVG charts]
  Evaluation[30 questions · gold SQL] --> Agent
  Evaluation --> Baseline[Rule agent · --baseline]
  Evaluation --> Report[evaluation.json · accuracy and latency]
```

The default mode uses **Qwen 2.5 Coder 7B through local Ollama** to generate parameterized SQL. The executor opens SQLite read-only, restricts tables and functions with an authorizer, and retries once if SQL execution fails. `python -m backend.evaluate --baseline` runs the previous deterministic agent for comparison. There is no paid API or data transfer.

## Evaluation results

Run locally against the fixed seed:

| Mode | Correct | Accuracy | Mean latency |
|---|---:|---:|---:|
| Qwen 2.5 Coder 7B (local) | 30 / 30 | 100% | 1,724.08 ms |
| Rule baseline | 30 / 30 | 100% | 1.24 ms |
| Qwen · unseen holdout | 15 / 20 | 75% | 1,409.31 ms |

The set covers revenue by product/month, monthly revenue, average order value, order count, repeat purchase rate, category conversion, and top product. The benchmark compares model and baseline results against reference SQL and writes details to `evaluation.json`, `evaluation-llm.json`, and `evaluation-baseline.json`. The 30/30 score measures only the known, tuned questions and should not be read as generalization.

### Unseen model holdout

A separate run uses 20 new, varied questions, including relative dates anchored to the available months, synonyms, compound queries, and one out-of-range forecast that should be refused. Expected values come directly from reference SQL; only Qwen is evaluated. Actual result: **15/20 correct (75%), 1,409.31 ms mean latency**. Run `python -m backend.evaluate_holdout`; the report is [`evaluation-holdout-llm.json`](evaluation-holdout-llm.json). Observed errors: revenue for the Tea category was treated as a product-name filter and returned zero; the repeat-customer question counted 601 customers with any order instead of 430 with at least two; and the top conversion used an incorrect correlated alias, returning Tea (0.48%) instead of Natural Care (0.79%). It also omitted the count in one compound response and returned a null average for catalog prices. This holdout is small and was run once; it is not statistical validation.

### Errors observed during prompt tuning

In the first run, before adding prompt examples, the model invented the year 2023 and filtered `products.name = 'ghee'`, returning zero for a November 2026 question. It also used integer division for average order value (off by one cent) and assumed November for a category-conversion question with no date range (0.61% instead of 0.63% over the full period). The prompt was updated; the table reports the final run, and `evaluation-llm.json` contains its actual SQL and answers.

Initial mistakes, SQLite-checked values, and fixes are recorded in [`evaluation-prompt-tuning.json`](evaluation-prompt-tuning.json); they are tuning observations and do not count toward the final score.

## Data

- 2,000 fictional paid orders from June through November 2026.
- 40 natural grocery, tea, and personal care products; 700 demo customers.
- Order items and category sessions generated from a fixed seed (`731905`).
- Schema: `products`, `customers`, `orders`, `order_items`, and `category_visits`.
- `category_visits` is synthetic data required to calculate conversion.
- The database is recreated by `python -m backend.seed`, saved as `data/commerce.sqlite`, and excluded from Git.

## Run locally (Windows PowerShell)

Requirements: Python 3.10+, Node.js 20.9+, Ollama, and about 4.7 GB of disk space for Qwen.

```powershell
cd C:\Users\HelisonDias\Repositorios\portfolio-painel-ia
python -m backend.seed
npm install
winget install --id Ollama.Ollama --exact
ollama pull qwen2.5-coder:7b
```

Start the API and web app in two terminals (Qwen is the default agent):

```powershell
python -m backend.server
```

To run the UI against the rule baseline instead, start the API with `python -m backend.server --baseline`.

```powershell
npm run dev
```

With Ollama running, compare both agents using `python -m backend.evaluate`. Qwen only: `python -m backend.evaluate --model`. Rules only: `python -m backend.evaluate --baseline`.

Open `http://localhost:3000`. The local API listens only on `127.0.0.1:8000` and does not send data to third parties. Run `npm run build` to validate a production build.

### Static Vercel demo

The Next.js build also works without SQLite, the Python API, or Ollama: outside `localhost`, the dashboard loads fictional metrics bundled in `src/app/demo-metrics.json`. The chat accepts two exact sample questions whose answers and SQL were pre-generated by the baseline; each answer is labeled **static demo, pre-generated, no LLM**. Other questions show a prompt to use the suggested examples. The [public demo](https://portfolio-painel-ia.vercel.app) is deployed on Vercel Hobby and does not expose a live SQL agent.

## Screenshots

Local run with real Qwen:

![Raiz dashboard at 1280 px](docs/screenshots/dashboard-1280.png)

![Raiz dashboard at 375 px](docs/screenshots/dashboard-375.png)

Vercel demo with pre-generated answer:

Desktop (1280 px):

![Vercel demo on desktop with a pre-generated answer](docs/screenshots/vercel-chat-1280.png)

Mobile (375 px):

![Vercel demo on mobile with a pre-generated answer](docs/screenshots/vercel-chat-375.png)

Vercel dashboard without the chat open:

![Vercel dashboard on desktop](docs/screenshots/vercel-dashboard-1280.png)
![Vercel dashboard on mobile](docs/screenshots/vercel-dashboard-375.png)

## Next steps

- Expand the holdout with more unseen paraphrases and dedicated SQL safety metrics.
- Add optional import from an owner-controlled test store while keeping fictional seed data as the default.
- Add date filters and product/category drill-downs.

## License and privacy

Portfolio code. Data is synthesized locally; the repository contains no real customer data or secrets. The public demo serves only static files and the bundled sample answers.
