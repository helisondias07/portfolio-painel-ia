# Raiz / Insights — painel de e-commerce + agente SQL

> Portfólio demonstrativo para vagas de Automação com IA, Análise de Dados e FDE. **Todos os pedidos, clientes, sessões e produtos deste projeto são fictícios.** Não use para decisões de negócio.

> **Demo ao vivo:** [raiz/insights na Vercel](https://portfolio-painel-ia.vercel.app) · a versão pública identifica as métricas fictícias e usa respostas pré-geradas no chat, sem LLM.

## O problema

Uma pessoa de operações precisa acompanhar receita, ticket médio, produtos, recompra e conversão sem depender de relatórios manuais. O MVP cria uma loja sintética reproduzível, carrega os dados em SQLite e oferece um painel local com perguntas em português que viram consultas SQL parametrizadas e somente leitura.

## Arquitetura

```mermaid
flowchart LR
  Seed[Gerador Python determinístico] --> SQLite[(SQLite local)]
  SQLite --> API[API Python · consultas somente leitura]
  API --> SQLAgent[Agente Qwen 2.5 Coder · SQL local]
  SQLAgent --> Ollama[Ollama · RTX 3060]
  API --> Dashboard[Next.js · painel e gráficos SVG]
  Evaluation[30 perguntas · SQL ouro] --> SQLAgent
  Evaluation --> Baseline[Agente de regras · --baseline]
  Evaluation --> Report[evaluation.json · acerto e latência]
```

O modo padrão usa **Qwen 2.5 Coder 7B via Ollama local** para gerar SQL parametrizada. O executor abre SQLite em modo somente leitura, restringe tabelas e funções pelo authorizer e permite uma nova tentativa se a SQL falhar. `python -m backend.evaluate --baseline` executa o agente determinístico anterior para comparação. Não há API paga ou envio de dados.

## Números da avaliação

Executado localmente sobre o seed fixo:

| Modo | Acertos | Acurácia | Latência média |
|---|---:|---:|---:|
| Qwen 2.5 Coder 7B (local) | 30 / 30 | 100% | 1.724,08 ms |
| Baseline de regras | 30 / 30 | 100% | 1,24 ms |
| Qwen · holdout inédito | 15 / 20 | 75% | 1.409,31 ms |

O conjunto abrange receita por produto/mês, faturamento mensal, ticket, contagem de pedidos, recompra, conversão por categoria e produto líder. O benchmark compara modelo e baseline com SQL de referência e grava detalhes em `evaluation.json`, `evaluation-llm.json` e `evaluation-baseline.json`. A pontuação 30/30 mede apenas essas perguntas conhecidas e ajustadas; não deve ser lida como generalização.

### Holdout inédito do modelo

Uma segunda rodada separada usa 20 perguntas inéditas e variadas, com datas relativas ancoradas nos meses disponíveis, sinônimos, consultas compostas e uma previsão fora do período que deve ser recusada. Os valores esperados são calculados diretamente pelas SQL de referência; só o Qwen é avaliado. Resultado real: **15/20 corretas (75%), latência média de 1.409,31 ms**. Execute com `python -m backend.evaluate_holdout`; o relatório fica em [`evaluation-holdout-llm.json`](evaluation-holdout-llm.json). Erros observados: a pergunta sobre receita de Chás foi tratada como filtro por nome de produto e retornou zero; a pergunta por clientes recorrentes contou 601 clientes com qualquer compra em vez dos 430 com duas ou mais; e a conversão líder foi calculada com alias correlacionado incorretamente, retornando Chás (0,48%) em vez de Cuidados naturais (0,79%). Também houve uma resposta sem a contagem pedida em consulta composta e uma média nula para preço cadastrado. O holdout é pequeno e foi executado uma vez; não é validação estatística.

### Erros observados durante o ajuste

Na primeira execução, antes dos exemplos no prompt, o modelo inventou o ano 2023 e filtrou `products.name = 'ghee'`, retornando zero para uma pergunta sobre novembro de 2026. Também usou divisão inteira no ticket médio (erro de 1 centavo) e assumiu novembro numa pergunta de conversão sem período (0,61% em vez de 0,63% no período completo). O prompt foi ajustado; a tabela mostra a rodada final, e `evaluation-llm.json` contém as SQL e respostas reais dessa rodada.

Os erros iniciais, seus valores conferidos no SQLite e as correções estão registrados em [`evaluation-prompt-tuning.json`](evaluation-prompt-tuning.json); eles são observações de ajuste, não integram a pontuação final.

## Dados

- 2.000 pedidos pagos fictícios entre junho e novembro de 2026.
- 40 produtos de mercearia, chás e cuidados naturais; 700 clientes de demonstração.
- Itens de pedido e sessões de categoria gerados por seed fixo (`731905`).
- Modelo: `products`, `customers`, `orders`, `order_items` e `category_visits`.
- `category_visits` é dado sintético adicional necessário para calcular conversão.
- O banco é recriado por `python -m backend.seed`; fica em `data/commerce.sqlite` e não entra no Git.

## Como rodar (Windows PowerShell)

Requisitos: Python 3.10+, Node.js 20.9+, Ollama e cerca de 4,7 GB livres para o Qwen local.

```powershell
cd C:\Users\HelisonDias\Repositorios\portfolio-painel-ia
python -m backend.seed
npm install
winget install --id Ollama.Ollama --exact
ollama pull qwen2.5-coder:7b
```

Em dois terminais, inicie a API e a interface (o agente padrão usa Qwen):

```powershell
python -m backend.server
```

Para comparar a interface com o baseline de regras, inicie a API com `python -m backend.server --baseline`.

```powershell
npm run dev
```

Com Ollama ativo, compare os dois agentes com `python -m backend.evaluate`. Só o Qwen: `python -m backend.evaluate --model`. Só as regras: `python -m backend.evaluate --baseline`.

Abra `http://localhost:3000`. A API local escuta apenas em `127.0.0.1:8000` e não envia dados para terceiros. Para validar o build de produção: `npm run build`.

### Demo estática para Vercel

O build Next.js também funciona sem SQLite, API Python ou Ollama: fora de `localhost`, o painel carrega métricas fictícias empacotadas em `src/app/demo-metrics.json`. O chat aceita duas perguntas exatas de amostra cujas respostas e SQL foram pré-geradas pelo baseline; a interface identifica cada resposta como **demo estática, pré-gerada e sem LLM**. Outras perguntas exibem instrução para usar as sugestões. A [demo pública](https://portfolio-painel-ia.vercel.app) está publicada no plano Vercel Hobby; não expõe um agente SQL ao vivo.

## Prints

Execução local com Qwen real:

![Painel Raiz em 1280 px](docs/screenshots/dashboard-1280.png)

![Painel Raiz em 375 px](docs/screenshots/dashboard-375.png)

Demo Vercel com resposta pré-gerada:

Desktop (1280 px):

![Demo Vercel em desktop, com resposta pré-gerada](docs/screenshots/vercel-chat-1280.png)

Celular (375 px):

![Demo Vercel em celular, com resposta pré-gerada](docs/screenshots/vercel-chat-375.png)

Painel Vercel sem chat aberto:

![Painel Vercel em desktop](docs/screenshots/vercel-dashboard-1280.png)
![Painel Vercel em celular](docs/screenshots/vercel-dashboard-375.png)

## Próximos passos

- Expandir o holdout para mais paráfrases inéditas e avaliar métricas específicas de segurança SQL.
- Adicionar importação opcional de uma loja de teste própria, mantendo o seed fictício como padrão.
- Incluir filtros de período e detalhamento por produto/categoria.

## Licença e privacidade

Código de portfólio. Dados sintetizados localmente; não há dado de cliente real nem segredo no repositório. A demo pública entrega somente os arquivos estáticos e as respostas de exemplo incluídas no projeto.
