1. O que muda: medir 20 perguntas inéditas do Qwen, incluindo variações, agregações e recusa fora de escopo.
2. Onde: `backend/evaluate_holdout.py`, `backend/server.py` e relatórios JSON da raiz.
3. Verificação: gold answers calculadas diretamente por SQL e comparação somente com Qwen, sem ajuste de prompt após a rodada.
4. O que muda: empacotar métricas fictícias e respostas pré-geradas para uma demo sem backend/LLM na Vercel.
5. Onde/verificação: `src/app/`, READMEs, build Next.js e commit local na branch existente; sem push/deploy.
