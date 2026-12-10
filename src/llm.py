import json
import os
from dataclasses import dataclass, field
from typing import Any, Callable

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionFunctionToolParam

import metrics as m

CATEGORIAS = ["Acessórios", "Casa Inteligente", "Eletrônicos", "Móveis", "Utilidades"]

_FILTROS = {
    "categoria": {
        "type": "string",
        "enum": CATEGORIAS,
        "description": "Filtra por uma categoria de produto. Omita para todas.",
    },
    "data_inicio": {
        "type": "string",
        "description": "Início do período, formato AAAA-MM-DD (inclusive). Omita para desde o começo.",
    },
    "data_fim": {
        "type": "string",
        "description": "Fim do período, formato AAAA-MM-DD (inclusive). Omita para até o fim.",
    },
}


def _tool(nome: str, descricao: str, extras: dict | None = None) -> ChatCompletionFunctionToolParam:
    return {
        "type": "function",
        "function": {
            "name": nome,
            "description": descricao,
            "parameters": {
                "type": "object",
                "properties": {**_FILTROS, **(extras or {})},
                "required": [],
            },
        },
    }


TOOLS: list[ChatCompletionFunctionToolParam] = [
    _tool("receita_total",
          "Receita (faturamento, total vendido em R$) dos pedidos concluídos."),
    _tool("total_pedidos",
          "Quantidade de pedidos (compras, vendas) concluídos."),
    _tool("ticket_medio",
          "Ticket médio: valor médio em R$ de cada pedido concluído."),
    _tool("produtos_vendidos",
          "Quantidade de unidades (itens, produtos) vendidas em pedidos concluídos."),
    _tool("clientes_unicos",
          "Número de clientes (compradores) diferentes com pedido concluído."),
    _tool("taxa_cancelamento",
          "Percentual de pedidos cancelados sobre todos os pedidos."),
    _tool("receita_por_mes",
          "Receita mês a mês. Use para evolução, tendência, melhor ou pior mês."),
    _tool("receita_media_por_cliente",
          "Receita média por cliente: quanto, em média, cada cliente gastou em R$."),
    _tool("top_cidades",
          "Ranking das cidades que mais vendem (receita e pedidos por cidade).",
          {"n": {"type": "integer", "description": "Quantas cidades listar (padrão 5)."}}),
    _tool("resumo_vendas",
          "Todos os indicadores de uma vez. Use para visão geral ou resumo."),
]


def _df_para_lista(df: pd.DataFrame) -> list[dict]:
    return df.round(2).to_dict(orient="records")


_FUNCOES: dict[str, Callable[..., Any]] = {
    "receita_total": m.receita_total,
    "total_pedidos": m.total_pedidos,
    "ticket_medio": m.ticket_medio,
    "produtos_vendidos": m.produtos_vendidos,
    "clientes_unicos": m.clientes_unicos,
    "taxa_cancelamento": m.taxa_cancelamento,
    "receita_por_mes": lambda d: _df_para_lista(m.receita_por_mes(d)),
    "receita_media_por_cliente": m.receita_media_por_cliente,
    "top_cidades": lambda d, n=5: _df_para_lista(m.top_cidades(d, int(n))),
    "resumo_vendas": m.resumo,
}


def executar(df: pd.DataFrame, nome: str, argumentos: dict) -> dict:
    if nome not in _FUNCOES:
        return {"erro": f"Ferramenta desconhecida: {nome}"}

    filtros = {
        "categorias": [argumentos["categoria"]] if argumentos.get("categoria") else None,
        "data_inicio": argumentos.get("data_inicio"),
        "data_fim": argumentos.get("data_fim"),
    }
    extras = {k: v for k, v in argumentos.items() if k not in _FILTROS}

    try:
        recorte = m.filtrar(df, **filtros)
        resultado = _FUNCOES[nome](recorte, **extras)
    except Exception as erro:
        return {"erro": str(erro)}

    return {"ferramenta": nome, "filtros": {k: v for k, v in argumentos.items() if k in _FILTROS},
            "resultado": resultado}


MAX_RODADAS = 5

SYSTEM_PROMPT = """Você é o DataPilot, um analista de vendas de uma loja.
Responda sempre em português do Brasil, de forma curta e clara.

Regras:
- Todo número da resposta deve vir de uma ferramenta. Nunca calcule nem invente valores.
- Se a pergunta pedir um número, chame a ferramenta adequada antes de responder.
- Valores em reais no formato R$ 1.234,56.
- Os dados cobrem o ano de 2025. Converta períodos como "primeiro trimestre"
  ou "março" em data_inicio e data_fim (AAAA-MM-DD).
- Se nenhuma ferramenta responde à pergunta, diga isso em vez de chutar.
"""


@dataclass
class Resposta:
    texto: str
    chamadas: list[dict] = field(default_factory=list)


def _cliente() -> OpenAI:
    load_dotenv(override=True)
    chave = os.getenv("OPENROUTER_API_KEY")
    if not chave:
        raise RuntimeError("OPENROUTER_API_KEY não encontrada. Copie .env.example para .env e preencha.")
    return OpenAI(base_url="https://openrouter.ai/api/v1", api_key=chave)


def modelo() -> str:
    load_dotenv(override=True)
    return os.getenv("OPENROUTER_MODEL", "openrouter/free")


def perguntar(df: pd.DataFrame, historico: list[dict], pergunta: str) -> Resposta:
    cliente = _cliente()
    mensagens = [{"role": "system", "content": SYSTEM_PROMPT}, *historico,
                 {"role": "user", "content": pergunta}]
    chamadas: list[dict] = []

    for _ in range(MAX_RODADAS):
        resposta = cliente.chat.completions.create(
            model=modelo(), messages=mensagens, tools=TOOLS, tool_choice="auto",
        )
        msg = resposta.choices[0].message

        if not msg.tool_calls:
            return Resposta(texto=msg.content or "(o modelo não respondeu)", chamadas=chamadas)

        mensagens.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            if call.type != "function":
                continue
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            resultado = executar(df, call.function.name, args)
            chamadas.append({"nome": call.function.name, "argumentos": args, "resultado": resultado})
            mensagens.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(resultado, ensure_ascii=False, default=str),
            })

    return Resposta(texto="Não consegui concluir a resposta. Tente reformular a pergunta.",
                    chamadas=chamadas)
