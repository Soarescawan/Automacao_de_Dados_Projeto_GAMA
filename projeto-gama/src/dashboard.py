"""Dashboard interativo: streamlit run src/dashboard.py."""

from __future__ import annotations

from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from arquivo import PASTA_DADOS, importaArquivo, listaArquivosDisponiveis
from estatisticas import (COL_BOLSISTA, COL_CURSO, COL_DATA, porBolsista, porCurso,
                          porDiaSemana, porDisciplina, porHorario, porMes, resumoMetricas)
from relatorio import gerarRelatorioBytes

st.set_page_config(page_title="Projeto Gama | Monitorias", page_icon="◉", layout="wide")
VERDE, VERDE_MEDIO, VERDE_CLARO, FUNDO, TEXTO = "#176F65", "#278B7B", "#8BD3BD", "#F5F8F8", "#263740"
CORES = [VERDE, VERDE_CLARO, "#F4B860", "#6E8FB5", "#D88983", "#A58CC3", "#D8D8A8", "#7AB6A8"]

st.markdown(f"""<style>
.stApp {{background:{FUNDO};color:{TEXTO}}} [data-testid="stSidebar"] {{background:#113F3A}}
[data-testid="stSidebar"] * {{color:#F4FAF9}} [data-testid="stSidebar"] .stMultiSelect span,[data-testid="stSidebar"] .stDateInput input {{color:{TEXTO}}}
.block-container {{max-width:1420px;padding-top:2.2rem;padding-bottom:3rem}}
.hero {{background:linear-gradient(120deg,#123F3A,{VERDE});border-radius:18px;color:white;padding:1.7rem 2rem;margin-bottom:1.3rem;box-shadow:0 12px 30px rgba(23,111,101,.17)}}
.hero small {{letter-spacing:.13em;font-weight:700;color:#BCE7DD}} .hero h1 {{margin:.25rem 0;font-size:2rem;color:white}} .hero p {{margin:0;color:#E2F3EF}}
.metric-card {{background:white;border:1px solid #D8E5E2;border-radius:13px;padding:1rem 1.1rem;min-height:108px;box-shadow:0 5px 14px rgba(17,63,58,.05)}}
.metric-label {{color:#6C7C8D;font-size:.73rem;font-weight:700;letter-spacing:.07em;text-transform:uppercase}} .metric-value {{color:{VERDE};font-size:1.75rem;font-weight:750;margin-top:.38rem}} .metric-detail {{color:#748494;font-size:.78rem;margin-top:.2rem}}
.section-title {{color:{VERDE};font-size:1rem;font-weight:800;letter-spacing:.08em;margin:1.6rem 0 .5rem}}
.legend-title {{color:{VERDE};font-size:.82rem;font-weight:800;letter-spacing:.07em;margin:.3rem 0 .45rem}}
.legend-table {{width:100%;border-collapse:collapse;background:white;border:1px solid #D8E5E2;border-radius:12px;overflow:hidden;font-size:.84rem}}
.legend-table th {{background:#EAF3F1;color:{VERDE};font-size:.68rem;letter-spacing:.05em;text-transform:uppercase;text-align:left;padding:.65rem .5rem}}
.legend-table td {{border-top:1px solid #E7EFED;padding:.55rem .5rem;vertical-align:middle}} .legend-table td:nth-child(3),.legend-table td:nth-child(4) {{text-align:right;white-space:nowrap}}
.color-dot {{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:7px;vertical-align:middle}}
div[data-testid="stPlotlyChart"] {{background:white;border:1px solid #D8E5E2;border-radius:13px;padding:.4rem}}
.stDownloadButton button {{background:{VERDE};color:white;border:0;border-radius:8px;font-weight:700}}
</style>""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def carregar(nome: str) -> pd.DataFrame | None:
    return importaArquivo(nome)

def card(coluna, titulo: str, valor: object, detalhe: str = "") -> None:
    coluna.markdown(f'<div class="metric-card"><div class="metric-label">{titulo}</div><div class="metric-value">{valor}</div><div class="metric-detail">{detalhe}</div></div>', unsafe_allow_html=True)

def estilo_grafico(fig, titulo: str):
    fig.update_layout(title={"text": titulo.upper(), "font": {"size": 14, "color": VERDE, "family": "Arial"}, "x": .03}, margin={"l": 20, "r": 20, "t": 52, "b": 35}, paper_bgcolor="white", plot_bgcolor="white", font={"color": TEXTO, "family": "Arial"}, showlegend=False)
    return fig

def grafico_pizza_com_tabela(dados: pd.DataFrame, titulo: str, limite: int = 8) -> None:
    """Rosca percentual e tabela-legenda sincronizada por cor."""
    if dados.empty:
        st.info(f"Sem dados para {titulo.lower()}.")
        return
    categoria = dados.columns[0]
    dados = dados.head(limite).copy()
    esquerda, direita = st.columns([3, 2], vertical_alignment="center")
    with esquerda:
        fig = px.pie(dados, names=categoria, values="Quantidade", hole=.62, color_discrete_sequence=CORES)
        fig.update_traces(textinfo="percent", textposition="inside", hovertemplate="<b>%{label}</b><br>%{value} atendimentos<br>%{percent}<extra></extra>")
        fig.update_layout(annotations=[{"text": f"<b>{dados['Quantidade'].sum()}</b><br>registros exibidos", "showarrow": False, "font": {"color": VERDE, "size": 15}}])
        st.plotly_chart(estilo_grafico(fig, titulo), use_container_width=True, config={"displayModeBar": False})
    with direita:
        linhas = "".join(
            f'<tr><td><span class="color-dot" style="background:{CORES[indice % len(CORES)]}"></span>{escape(str(linha[categoria]))}</td><td>{int(linha["Quantidade"])}</td><td>{linha["Percentual"]:.1f}%</td></tr>'
            for indice, (_, linha) in enumerate(dados.iterrows())
        )
        st.markdown(f'<div class="legend-title">LEGENDA E ESTATÍSTICAS</div><table class="legend-table"><thead><tr><th>Categoria</th><th>Qtd.</th><th>%</th></tr></thead><tbody>{linhas}</tbody></table>', unsafe_allow_html=True)

arquivos = listaArquivosDisponiveis()
if not arquivos:
    st.warning(f"Nenhuma planilha CSV, XLS ou XLSX em `{PASTA_DADOS}`. Adicione um arquivo para começar.")
    st.stop()

# O painel usa uma só fonte por vez e sempre lê a primeira aba dessa planilha.
padrao = next((nome for nome in arquivos if nome.lower().endswith((".xlsx", ".xls"))), arquivos[0])
with st.sidebar:
    st.markdown("## Projeto Gama")
    st.caption("Painel de acompanhamento de monitorias")
    arquivo = st.selectbox("Planilha de dados", arquivos, index=arquivos.index(padrao))
    st.caption("Leitura: primeira aba da planilha selecionada.")

df = carregar(arquivo)
if df is None:
    st.error("A planilha não contém todas as colunas obrigatórias.")
    st.stop()

with st.sidebar:
    st.markdown("---\n### Filtros")
    cursos = sorted(df[COL_CURSO].dropna().astype(str).unique())
    bolsistas = sorted(df[COL_BOLSISTA].dropna().astype(str).unique())
    curso_selecionado = st.multiselect("Curso", cursos)
    bolsista_selecionado = st.multiselect("Bolsista", bolsistas)
    datas = pd.to_datetime(df[COL_DATA], errors="coerce", dayfirst=True)
    if datas.notna().any():
        inicio, fim = st.date_input("Período do registro", value=(datas.min().date(), datas.max().date()))
    else:
        inicio = fim = None

filtrado = df.copy()
if curso_selecionado:
    filtrado = filtrado[filtrado[COL_CURSO].astype(str).isin(curso_selecionado)]
if bolsista_selecionado:
    filtrado = filtrado[filtrado[COL_BOLSISTA].astype(str).isin(bolsista_selecionado)]
if inicio and fim:
    data_filtrada = pd.to_datetime(filtrado[COL_DATA], errors="coerce", dayfirst=True)
    filtrado = filtrado[data_filtrada.between(pd.Timestamp(inicio), pd.Timestamp(fim))]

metricas = resumoMetricas(filtrado)
st.markdown(f'<div class="hero"><small>RELATÓRIO DE ATIVIDADES</small><h1>Monitorias • Projeto Gama</h1><p>Visão consolidada da planilha <b>{arquivo}</b> — {len(filtrado):,} registros no recorte atual.</p></div>', unsafe_allow_html=True)
arquivo_pdf = gerarRelatorioBytes(filtrado, f"{arquivo} | filtros aplicados")
topo_esq, topo_dir = st.columns([4, 1])
with topo_esq:
    st.markdown('<div class="section-title">VISÃO EXECUTIVA</div>', unsafe_allow_html=True)
with topo_dir:
    st.download_button("Baixar relatório em PDF", data=arquivo_pdf, file_name="relatorio_monitorias_projeto_gama.pdf", mime="application/pdf", use_container_width=True)

linha1 = st.columns(4)
card(linha1[0], "Atendimentos", metricas["Total de atendimentos"], f"{metricas['Período inicial']} a {metricas['Período final']}")
card(linha1[1], "Alunos únicos", metricas["Alunos únicos"], f"Média de {metricas['Atendimentos por aluno']} atendimentos/aluno")
card(linha1[2], "Cursos atendidos", metricas["Cursos atendidos"], f"{metricas['Disciplinas atendidas']} disciplinas registradas")
card(linha1[3], "Bolsistas ativos", metricas["Bolsistas ativos"], f"{metricas['Registros com data válida (%)']}% das datas válidas")

st.markdown('<div class="section-title">DISTRIBUIÇÕES E ESTATÍSTICAS</div>', unsafe_allow_html=True)
grafico_pizza_com_tabela(porCurso(filtrado), "Atendimentos por curso")
grafico_pizza_com_tabela(porDisciplina(filtrado), "Atendimentos por disciplina")
grafico_pizza_com_tabela(porBolsista(filtrado), "Atendimentos por bolsista")
grafico_pizza_com_tabela(porHorario(filtrado), "Atendimentos por horário")
grafico_pizza_com_tabela(porMes(filtrado), "Evolução mensal")
grafico_pizza_com_tabela(porDiaSemana(filtrado), "Atendimentos por dia da semana")

with st.expander("Ver todas as categorias da planilha"):
    aba1, aba2, aba3 = st.tabs(["Cursos", "Disciplinas", "Bolsistas"])
    with aba1:
        st.dataframe(porCurso(filtrado), use_container_width=True, hide_index=True)
    with aba2:
        st.dataframe(porDisciplina(filtrado), use_container_width=True, hide_index=True)
    with aba3:
        st.dataframe(porBolsista(filtrado), use_container_width=True, hide_index=True)
