"""Métricas reutilizáveis para os registros de atendimento do Projeto Gama."""

from __future__ import annotations

import re
import unicodedata

import pandas as pd

COL_DATA = "Carimbo de data/hora"
COL_HORARIO = "Horário do atendimento"
COL_CURSO = "Curso"
COL_OUTRO_CURSO = "Em caso de outro, especifique o curso"
COL_MATRICULA = "Número de Matrícula"
COL_DISCIPLINA = "Disciplina de matemática que está cursando"
COL_OUTRA_DISCIPLINA = "Em caso de outro, especifique a disciplina"
COL_TURMA = "Turma da disciplina que está cursando (Ex. M1, T1)"
COL_BOLSISTA = "Nome do Bolsista"

DIAS_SEMANA = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]

def removerAcentos(texto: str) -> str:
    return "".join(
        caractere
        for caractere in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caractere) != "Mn"
    )

def limparTexto(valor: object) -> str:
    """Padroniza valores vazios para análise, sem expor dados pessoais."""
    if pd.isna(valor):
        return "Não informado"
    texto = re.sub(r"\s+", " ", str(valor).strip())
    return texto if texto else "Não informado"

def _serie_padronizada(df: pd.DataFrame, campo: str, titulo: bool = False) -> pd.Series:
    serie = df[campo].map(limparTexto)
    serie = serie.str.lower().map(removerAcentos)
    return serie.str.title() if titulo else serie

def contagemPorCampo(df: pd.DataFrame, campo: str, titulo: bool = False) -> pd.DataFrame:
    """Conta categorias e inclui percentuais para tornar o resultado comparável."""
    contagem = _serie_padronizada(df, campo, titulo).value_counts(dropna=False)
    resultado = contagem.rename_axis(campo).reset_index(name="Quantidade")
    total = resultado["Quantidade"].sum()
    resultado["Percentual"] = (resultado["Quantidade"] / total * 100).round(1) if total else 0.0
    return resultado

def _campo_com_outro(df: pd.DataFrame, campo: str, campo_outro: str) -> pd.DataFrame:
    copia = df.copy()
    principal = copia[campo].map(limparTexto)
    outro = copia[campo_outro].map(limparTexto)
    usa_outro = principal.str.lower().str.contains("outro", na=False) & (outro != "Não informado")
    copia[campo] = principal.where(~usa_outro, outro)
    return contagemPorCampo(copia, campo, titulo=True)

def porCurso(df: pd.DataFrame) -> pd.DataFrame:
    return _campo_com_outro(df, COL_CURSO, COL_OUTRO_CURSO)

def porDisciplina(df: pd.DataFrame) -> pd.DataFrame:
    return _campo_com_outro(df, COL_DISCIPLINA, COL_OUTRA_DISCIPLINA)

def porBolsista(df: pd.DataFrame) -> pd.DataFrame:
    return contagemPorCampo(df, COL_BOLSISTA, titulo=True)

def porTurma(df: pd.DataFrame) -> pd.DataFrame:
    return contagemPorCampo(df, COL_TURMA, titulo=True)

def porHorario(df: pd.DataFrame) -> pd.DataFrame:
    return contagemPorCampo(df, COL_HORARIO, titulo=True)

def _datas(df: pd.DataFrame) -> pd.Series:
    # dayfirst cobre a exportação usual de formulários no formato brasileiro.
    return pd.to_datetime(df[COL_DATA], errors="coerce", dayfirst=True)

def porMes(df: pd.DataFrame) -> pd.DataFrame:
    datas = _datas(df).dropna()
    if datas.empty:
        return pd.DataFrame(columns=["Mês", "Quantidade", "Percentual"])
    resultado = datas.dt.to_period("M").value_counts().sort_index().rename_axis("Mês").reset_index(name="Quantidade")
    resultado["Mês"] = resultado["Mês"].astype(str)
    resultado["Percentual"] = (resultado["Quantidade"] / len(datas) * 100).round(1)
    return resultado

def porDiaSemana(df: pd.DataFrame) -> pd.DataFrame:
    dias = _datas(df).dropna().dt.dayofweek.value_counts().reindex(range(7), fill_value=0)
    resultado = pd.DataFrame({"Dia da semana": DIAS_SEMANA, "Quantidade": dias.values})
    total = resultado["Quantidade"].sum()
    resultado["Percentual"] = (resultado["Quantidade"] / total * 100).round(1) if total else 0.0
    return resultado

def porHoraRegistro(df: pd.DataFrame) -> pd.DataFrame:
    horas = _datas(df).dropna().dt.hour.value_counts().sort_index()
    resultado = horas.rename_axis("Hora").reset_index(name="Quantidade")
    resultado["Hora"] = resultado["Hora"].map(lambda hora: f"{hora:02d}:00")
    total = resultado["Quantidade"].sum()
    resultado["Percentual"] = (resultado["Quantidade"] / total * 100).round(1) if total else 0.0
    return resultado

def totalMonitorias(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"Total de monitorias": [len(df)]})

def alunosUnicos(df: pd.DataFrame) -> pd.DataFrame:
    matriculas = df[COL_MATRICULA].map(limparTexto)
    validas = matriculas[matriculas != "Não informado"]
    return pd.DataFrame({"Alunos únicos": [validas.nunique()]})

def resumoMetricas(df: pd.DataFrame) -> dict[str, object]:
    """Indicadores agregados, seguros para exibição em PDF e dashboard."""
    total = len(df)
    unicos = int(alunosUnicos(df).iloc[0, 0])
    datas = _datas(df).dropna()
    curso = porCurso(df)
    disciplina = porDisciplina(df)
    bolsista = porBolsista(df)
    return {
        "Total de atendimentos": total,
        "Alunos únicos": unicos,
        "Atendimentos por aluno": round(total / unicos, 2) if unicos else 0,
        "Cursos atendidos": len(curso),
        "Disciplinas atendidas": len(disciplina),
        "Bolsistas ativos": len(bolsista),
        "Período inicial": datas.min().strftime("%d/%m/%Y") if not datas.empty else "Não disponível",
        "Período final": datas.max().strftime("%d/%m/%Y") if not datas.empty else "Não disponível",
        "Curso mais atendido": curso.iloc[0, 0] if not curso.empty else "Não disponível",
        "Disciplina mais atendida": disciplina.iloc[0, 0] if not disciplina.empty else "Não disponível",
        "Bolsista com mais atendimentos": bolsista.iloc[0, 0] if not bolsista.empty else "Não disponível",
        "Registros com data válida (%)": round(len(datas) / total * 100, 1) if total else 0,
    }
