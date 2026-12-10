import plotly.express as px
import streamlit as st

import metrics as m
from preprocess import SAIDA, carregar_limpo

st.set_page_config(page_title="DataPilot", page_icon=":material/dashboard:", layout="wide")

ROXO = "#c4a7ff"


@st.cache_data
def dados():
    if not SAIDA.exists():
        st.error("Arquivo limpo não encontrado. Rode antes: `uv run src/preprocess.py`")
        st.stop()
    return carregar_limpo()


def painel():
    df = dados()

    with st.sidebar:
        st.subheader(":material/tune: Controle")
        st.caption("Filtre a visualização")
        categorias = st.pills(
            "Categorias", sorted(df["categoria"].unique()), selection_mode="multi",
        )

    recorte = m.filtrar(df, categorias=categorias or None)
    mensal = m.receita_por_mes(recorte)

    titulo, selo = st.columns([4, 1], vertical_alignment="center")
    titulo.title(":material/dashboard: DataPilot")
    titulo.caption("Visão consolidada das vendas por categoria e período.")
    selo.badge("Painel de vendas", icon=":material/dashboard:")

    if recorte.empty:
        st.info("Nenhum pedido para esse filtro.")
        return

    c1, c2, c3 = st.columns([2, 1, 1])
    c1.metric(":material/payments: Receita total", m.brl(m.receita_total(recorte)),
              border=True, chart_data=mensal["receita"].tolist(), chart_type="area")
    c2.metric(":material/receipt_long: Pedidos", m.total_pedidos(recorte), border=True)
    c2.metric(":material/sell: Ticket médio", m.brl(m.ticket_medio(recorte)), border=True)
    c3.metric(":material/group: Clientes únicos", m.clientes_unicos(recorte), border=True)
    c3.metric(":material/person: Receita média/cliente",
              m.brl(m.receita_media_por_cliente(recorte)), border=True)

    c4, c5 = st.columns(2)
    c4.metric(":material/inventory_2: Unidades vendidas", m.produtos_vendidos(recorte), border=True)
    c5.metric(":material/cancel: Taxa de cancelamento",
              f"{m.taxa_cancelamento(recorte):.2f}%".replace(".", ","), border=True)

    with st.container(border=True):
        st.subheader(":material/show_chart: Receita por mês")
        fig = px.area(mensal, x="mes", y="receita", markers=True,
                      labels={"mes": "", "receita": ""})
        fig.update_traces(line_color=ROXO, fillcolor="rgba(196,167,255,0.15)",
                          hovertemplate="%{x}<br>R$ %{y:,.2f}<extra></extra>")
        fig.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0),
                          yaxis_tickprefix="R$ ", separators=",.")
        st.plotly_chart(fig, width="stretch")

    with st.container(border=True):
        st.subheader(":material/location_city: Top 5 cidades por receita")
        top = m.top_cidades(recorte, 5).sort_values("receita")
        fig = px.bar(top, x="receita", y="cidade", orientation="h", text="receita",
                     labels={"receita": "", "cidade": ""}, custom_data=["pedidos"])
        fig.update_traces(marker_color=ROXO, texttemplate="R$ %{text:,.0f}",
                          hovertemplate="%{y}<br>R$ %{x:,.2f}<br>%{customdata[0]} pedidos<extra></extra>")
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0),
                          xaxis_visible=False, separators=",.")
        st.plotly_chart(fig, width="stretch")


def chat():
    from llm import modelo, perguntar

    st.title(":material/forum: Converse com os dados")
    st.caption(f"O agente consulta os indicadores calculados para responder sobre as vendas. "
               f"Modelo: `{modelo()}`")

    if "mensagens" not in st.session_state:
        st.session_state.mensagens = []

    for msg in st.session_state.mensagens:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            _mostrar_chamadas(msg.get("chamadas"))

    if not st.session_state.mensagens:
        st.caption("Experimente: *Qual a receita total?* · *Quais as 3 cidades que mais vendem?* · "
                   "*Qual foi o ticket médio de Eletrônicos no primeiro trimestre?*")

    pergunta = st.chat_input("Faça uma pergunta sobre os dados")
    if not pergunta:
        return

    with st.chat_message("user"):
        st.markdown(pergunta)

    historico = [{"role": x["role"], "content": x["content"]} for x in st.session_state.mensagens]
    with st.chat_message("assistant"):
        with st.spinner("Consultando os dados..."):
            try:
                resposta = perguntar(dados(), historico, pergunta)
                texto, chamadas = resposta.texto, resposta.chamadas
            except Exception as erro:
                texto = (f"Não consegui falar com o modelo agora ({type(erro).__name__}: {erro}). "
                         "O modelo gratuito tem limite de uso; tente de novo em instantes.")
                chamadas = []
        st.markdown(texto)
        _mostrar_chamadas(chamadas)

    st.session_state.mensagens += [
        {"role": "user", "content": pergunta},
        {"role": "assistant", "content": texto, "chamadas": chamadas},
    ]


def _mostrar_chamadas(chamadas):
    if not chamadas:
        return
    with st.expander(f":material/build: {len(chamadas)} ferramenta(s) usada(s)"):
        for c in chamadas:
            st.markdown(f"**`{c['nome']}`** com `{c['argumentos'] or '{}'}`")
            st.json(c["resultado"], expanded=False)


pg = st.navigation([
    st.Page(painel, title="Painel", icon=":material/dashboard:", default=True),
    st.Page(chat, title="Converse com os dados", icon=":material/forum:", url_path="chat"),
])
pg.run()
