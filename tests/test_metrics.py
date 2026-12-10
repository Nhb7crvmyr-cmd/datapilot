import pandas as pd
import pytest

import metrics as m
import llm
from preprocess import preparar


@pytest.fixture
def df():
    bruto = pd.DataFrame({
        "pedido_id": ["P1", "P2", "P3", "P4", "P4"],
        "data": ["2025-01-10", "2025-01-20", "2025-02-05", "data-invalida", "data-invalida"],
        "produto": ["A", "B", "A", "C", "C"],
        "categoria": ["Móveis", "Acessórios", "Móveis", "Móveis", "Móveis"],
        "cliente_id": ["C1", "C1", "C2", "C3", "C3"],
        "cidade": ["Recife", "Recife", "Salvador", "Recife", "Recife"],
        "canal": ["site"] * 5,
        "quantidade": [2, 1, 3, 1, 1],
        "preco_unitario": [100.0, 50.0, 10.0, 999.0, 999.0],
        "status": [" CONCLUIDO", "Concluido", "concluido", "Cancelado", "Cancelado"],
    })
    return preparar(bruto)


def test_limpeza(df):
    assert len(df) == 4
    assert set(df["status"]) == {"concluido", "cancelado"}
    assert df["data"].isna().sum() == 1
    assert df["mes"].isna().sum() == 1


def test_metricas(df):
    assert m.receita_total(df) == 280.0
    assert m.total_pedidos(df) == 3
    assert m.ticket_medio(df) == pytest.approx(93.33)
    assert m.produtos_vendidos(df) == 6
    assert m.clientes_unicos(df) == 2
    assert m.receita_media_por_cliente(df) == 140.0
    assert m.taxa_cancelamento(df) == 25.0


def test_divisao_por_zero(df):
    vazio = df.iloc[0:0]
    assert m.ticket_medio(vazio) == 0.0
    assert m.taxa_cancelamento(vazio) == 0.0
    assert m.receita_media_por_cliente(vazio) == 0.0


def test_receita_por_mes(df):
    mensal = m.receita_por_mes(df)
    assert mensal["mes"].tolist() == ["2025-01", "2025-02"]
    assert mensal["receita"].tolist() == [250.0, 30.0]


def test_top_cidades(df):
    top = m.top_cidades(df, 1)
    assert top.loc[0, "cidade"] == "Recife"
    assert top.loc[0, "receita"] == 250.0


def test_filtro_categoria_e_periodo(df):
    assert m.receita_total(m.filtrar(df, categorias=["Móveis"])) == 230.0
    assert m.receita_total(m.filtrar(df, data_inicio="2025-02-01", data_fim="2025-02-28")) == 30.0


def test_ferramenta_bate_com_painel(df):
    r = llm.executar(df, "receita_total", {"categoria": "Móveis"})
    assert r["resultado"] == m.receita_total(m.filtrar(df, categorias=["Móveis"]))
    r = llm.executar(df, "top_cidades", {"n": 1})
    assert r["resultado"][0]["cidade"] == "Recife"
    assert "erro" in llm.executar(df, "nao_existe", {})


def test_todas_as_ferramentas_tem_funcao():
    nomes = {t["function"]["name"] for t in llm.TOOLS}
    assert nomes == set(llm._FUNCOES)
