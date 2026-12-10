import pandas as pd

STATUS_CONCLUIDO = "concluido"
STATUS_CANCELADO = "cancelado"


def pedidos_concluidos(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["status"] == STATUS_CONCLUIDO].copy()


def filtrar(
    df: pd.DataFrame,
    categorias: list[str] | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> pd.DataFrame:
    if categorias:
        df = df[df["categoria"].isin(categorias)]
    if data_inicio:
        df = df[df["data"] >= pd.Timestamp(data_inicio)]
    if data_fim:
        df = df[df["data"] <= pd.Timestamp(data_fim)]
    return df


def receita_total(df: pd.DataFrame) -> float:
    return round(float(pedidos_concluidos(df)["receita"].sum()), 2)


def total_pedidos(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["pedido_id"].nunique())


def ticket_medio(df: pd.DataFrame) -> float:
    pedidos = total_pedidos(df)
    if pedidos == 0:
        return 0.0
    return round(receita_total(df) / pedidos, 2)


def produtos_vendidos(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["quantidade"].sum())


def clientes_unicos(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["cliente_id"].nunique())


def taxa_cancelamento(df: pd.DataFrame) -> float:
    total = df["pedido_id"].nunique()
    if total == 0:
        return 0.0
    cancelados = df.loc[df["status"] == STATUS_CANCELADO, "pedido_id"].nunique()
    return round(cancelados / total * 100, 2)


def receita_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    validos = pedidos_concluidos(df).dropna(subset=["mes"])
    return (
        validos.groupby("mes", as_index=False)["receita"].sum()
        .sort_values("mes")
        .reset_index(drop=True)
    )


def receita_media_por_cliente(df: pd.DataFrame) -> float:
    clientes = clientes_unicos(df)
    if clientes == 0:
        return 0.0
    return round(receita_total(df) / clientes, 2)


def top_cidades(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    return (
        pedidos_concluidos(df)
        .groupby("cidade", as_index=False)
        .agg(receita=("receita", "sum"), pedidos=("pedido_id", "nunique"))
        .sort_values("receita", ascending=False)
        .head(n)
        .reset_index(drop=True)
    )


def resumo(df: pd.DataFrame) -> dict:
    return {
        "receita_total": receita_total(df),
        "total_pedidos": total_pedidos(df),
        "ticket_medio": ticket_medio(df),
        "produtos_vendidos": produtos_vendidos(df),
        "clientes_unicos": clientes_unicos(df),
        "receita_media_por_cliente": receita_media_por_cliente(df),
        "taxa_cancelamento_pct": taxa_cancelamento(df),
    }


def brl(valor: float) -> str:
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"
