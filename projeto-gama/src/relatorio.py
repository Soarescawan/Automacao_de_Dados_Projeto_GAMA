"""Gera um relatório PDF consolidado das monitorias.

Exemplo: python3 src/relatorio.py --arquivo atendimentos.xlsx
"""

from __future__ import annotations

import argparse
import textwrap
from datetime import datetime
from io import BytesIO
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from arquivo import PASTA_EXPORTS, importaArquivo
from estatisticas import porBolsista, porCurso, porDiaSemana, porDisciplina, porHorario, porMes, resumoMetricas


VERDE = "#176f65"
VERDE_CLARO = "#8bd3bd"
FUNDO = "#f5f8f8"
CORES = [VERDE, VERDE_CLARO, "#f4b860", "#6e8fb5", "#d88983", "#a58cc3", "#d8d8a8", "#7ab6a8"]


def _grafico(dados, titulo: str) -> BytesIO:
    """Gráfico de rosca percentual acompanhado da legenda estatística."""
    dados = dados.head(8).copy()
    coluna_categoria = dados.columns[0]
    fig, (ax, legenda) = plt.subplots(1, 2, figsize=(8, 3.6), gridspec_kw={"width_ratios": [1.05, 1.25]}, facecolor="white")
    ax.pie(dados["Quantidade"], autopct="%1.0f%%", startangle=90, colors=CORES,
           wedgeprops={"width": .58, "edgecolor": "white"}, textprops={"fontsize": 8, "fontweight": "bold"})
    ax.text(0, 0, f"{dados['Quantidade'].sum()}\nexibidos", ha="center", va="center", color=VERDE, fontsize=10, fontweight="bold")
    ax.axis("equal")
    legenda.axis("off")
    legenda.text(0, 1.02, "LEGENDA E ESTATÍSTICAS", color=VERDE, fontsize=9, fontweight="bold", transform=legenda.transAxes)
    for indice, (_, linha) in enumerate(dados.iterrows()):
        y = .89 - indice * .112
        nome = "\n".join(textwrap.wrap(str(linha[coluna_categoria]), width=25, break_long_words=False))
        legenda.scatter(.02, y, s=45, color=CORES[indice % len(CORES)], transform=legenda.transAxes)
        legenda.text(.08, y, nome, va="center", fontsize=7.2, color="#263740", transform=legenda.transAxes)
        legenda.text(.98, y, f"{int(linha['Quantidade'])}  |  {linha['Percentual']:.1f}%", va="center", ha="right", fontsize=7.2, color=VERDE, fontweight="bold", transform=legenda.transAxes)
    fig.suptitle(titulo.upper(), fontweight="bold", color=VERDE, x=.05, ha="left", fontsize=11)
    fig.tight_layout()
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    buffer.seek(0)
    return buffer


def gerarRelatorioBytes(df, fonte: str = "Planilha de monitorias") -> bytes:
    """Monta um PDF visual a partir de um único DataFrame já filtrado."""
    buffer_pdf = BytesIO()
    documento = SimpleDocTemplate(buffer_pdf, pagesize=A4, rightMargin=1.4 * cm, leftMargin=1.4 * cm, topMargin=1.3 * cm, bottomMargin=1.3 * cm)
    estilos = getSampleStyleSheet()
    estilos.add(ParagraphStyle(name="TituloGama", parent=estilos["Title"], textColor=colors.HexColor(VERDE), fontSize=25, leading=29, spaceAfter=4))
    estilos.add(ParagraphStyle(name="SecaoGama", parent=estilos["Heading2"], textColor=colors.HexColor(VERDE), fontSize=12, leading=16, spaceBefore=10, spaceAfter=7))
    elementos = [Paragraph("RELATÓRIO DE MONITORIAS", estilos["TituloGama"])]
    elementos += [Paragraph("PROJETO GAMA", estilos["SecaoGama"]), Paragraph(f"Fonte: {fonte} &nbsp; • &nbsp; Gerado em {datetime.now():%d/%m/%Y %H:%M}", estilos["Normal"]), Spacer(1, 12)]

    metricas = resumoMetricas(df)
    linhas = [["Indicador", "Valor"]] + [[chave, str(valor)] for chave, valor in metricas.items()]
    tabela = Table(linhas, colWidths=[9 * cm, 8 * cm])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(VERDE)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#d7e3e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(FUNDO)]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elementos += [Paragraph("01  |  RESUMO EXECUTIVO", estilos["SecaoGama"]), tabela, Spacer(1, 12)]

    secoes = [
        ("Atendimentos por curso", porCurso(df)),
        ("Atendimentos por disciplina", porDisciplina(df)),
        ("Atendimentos por bolsista", porBolsista(df)),
        ("Atendimentos por horário", porHorario(df)),
        ("Evolução mensal", porMes(df)),
        ("Atendimentos por dia da semana", porDiaSemana(df)),
    ]
    for indice, (titulo, dados) in enumerate(secoes):
        if dados.empty:
            continue
        elementos += [Paragraph(f"{indice + 2:02d}  |  {titulo.upper()}", estilos["SecaoGama"]), Image(_grafico(dados, titulo), width=17 * cm, height=7.6 * cm), Spacer(1, 7)]
        if indice == 2:
            elementos.append(PageBreak())

    documento.build(elementos)
    buffer_pdf.seek(0)
    return buffer_pdf.getvalue()


def gerarRelatorio(caminho_arquivo: str) -> Path:
    """Importa uma planilha da pasta data e salva o PDF em exports."""
    df = importaArquivo(caminho_arquivo)
    if df is None:
        raise ValueError("Arquivo inválido: confira se as colunas obrigatórias estão presentes.")
    PASTA_EXPORTS.mkdir(exist_ok=True)
    destino = PASTA_EXPORTS / f"relatorio_monitorias_{datetime.now():%Y-%m-%d_%H-%M-%S}.pdf"
    destino.write_bytes(gerarRelatorioBytes(df, caminho_arquivo))
    return destino


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera relatório PDF das monitorias.")
    parser.add_argument("--arquivo", required=True, help="Nome do CSV/XLSX localizado na pasta data")
    args = parser.parse_args()
    try:
        print(f"PDF gerado em: {gerarRelatorio(args.arquivo)}")
    except (FileNotFoundError, ValueError) as erro:
        parser.error(str(erro))


if __name__ == "__main__":
    main()
