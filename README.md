# DataPilot

Painel de vendas com chat em linguagem natural. O Python calcula as métricas; o modelo (OpenRouter) escolhe a função e responde.

Dados: base sintética de vendas 2025 (`data/sales.csv`), gerada por `src/generate_data.py`.

## Rodar

```bash
uv sync
uv run src/preprocess.py
cp .env.example .env   # preencher OPENROUTER_API_KEY
uv run streamlit run main.py
```

Testes: `uv run pytest`

## Estrutura

```
datapilot/
├── data/sales.csv
├── data_processed/sales_clean.csv
├── src/
│   ├── app.py
│   ├── llm.py
│   ├── metrics.py
│   ├── preprocess.py
│   └── generate_data.py
├── tests/
├── main.py
├── .env.example
├── pyproject.toml
└── uv.lock
```

## Ferramentas do chat

`receita_total`, `total_pedidos`, `ticket_medio`, `produtos_vendidos`, `clientes_unicos`, `taxa_cancelamento`, `receita_por_mes`, `receita_media_por_cliente`, `top_cidades`, `resumo_vendas`

Filtros opcionais: `categoria`, `data_inicio`, `data_fim`.

## Melhorias

- Receita média por cliente
- Top 5 cidades
- Filtro por período nas ferramentas

## Prints

![Painel](docs/prints/painel.png)
![Chat](docs/prints/chat.png)
