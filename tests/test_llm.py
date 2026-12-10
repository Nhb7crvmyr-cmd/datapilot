from types import SimpleNamespace as NS

import pandas as pd

import llm


class ModeloFalso:

    def __init__(self):
        self.recebido = []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, **kwargs):
        self.recebido.append(kwargs["messages"])
        if len(self.recebido) == 1:
            call = NS(id="c1", type="function",
                      function=NS(name="receita_total", arguments='{"categoria": "Móveis"}'))
            msg = NS(content=None, tool_calls=[call],
                     model_dump=lambda **_: {"role": "assistant", "tool_calls": [
                         {"id": "c1", "type": "function",
                          "function": {"name": "receita_total", "arguments": '{"categoria": "Móveis"}'}}]})
        else:
            resultado = kwargs["messages"][-1]["content"]
            msg = NS(content=f"Resposta baseada em {resultado}", tool_calls=None)
        return NS(choices=[NS(message=msg)])


def test_laco_de_ferramentas(monkeypatch):
    falso = ModeloFalso()
    monkeypatch.setattr(llm, "_cliente", lambda: falso)
    df = pd.DataFrame({
        "pedido_id": ["P1", "P2"], "categoria": ["Móveis", "Acessórios"],
        "status": ["concluido", "concluido"], "receita": [100.0, 50.0],
        "data": pd.to_datetime(["2025-01-01", "2025-01-02"]),
    })

    r = llm.perguntar(df, [], "Quanto vendeu Móveis?")

    assert len(falso.recebido) == 2
    assert r.chamadas[0]["nome"] == "receita_total"
    assert r.chamadas[0]["resultado"]["resultado"] == 100.0
    assert "100.0" in r.texto
