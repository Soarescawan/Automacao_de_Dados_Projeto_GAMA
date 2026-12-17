# Projeto Gama

Ferramenta de linha de comando para processar e analisar dados de monitorias, gerando estatísticas a partir de planilhas exportadas de formulários de atendimento.

## Funcionalidades

- Importação de dados de monitorias a partir de arquivos `.csv`, `.xls` ou `.xlsx` (primeira aba da planilha)
- Validação automática das colunas obrigatórias antes da análise.
- Indicadores de atendimentos, alunos únicos, cursos, disciplinas e bolsistas ativos.
- Rankings com os nomes completos de cursos, disciplinas e bolsistas, acompanhados das respectivas quantidades e percentuais.
- Gráficos de distribuição por curso, disciplina, bolsista, horário, mês e dia da semana.
- Dashboard interativo com filtros, cartões de indicadores, visual de relatório e download do PDF com o mesmo recorte filtrado.
- Relatório PDF consolidado, com indicadores e gráficos
- Exportação dos resultados para `.xlsx` ou `.csv`

## Requisitos

- Python 3.14+
- Dependências listadas em [requirements.txt](requirements.txt):
  - pandas
  - openpyxl
  - streamlit, plotly, matplotlib e reportlab

## Instalação

```bash
# Criar e ativar o ambiente virtual
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Linux/macOS

# Instalar as dependências
pip install -r requirements.txt
```

## Uso

1. Coloque o(s) arquivo(s) de dados (`.csv` ou `.xlsx`) na pasta `data/`.
2. Execute o programa:

```bash
python src/main.py
```

3. Selecione o arquivo desejado e navegue pelo menu para consultar as estatísticas e, se quiser, exportá-las para `exports/`.

## Gerar relatório PDF

Com o arquivo já colocado em `data/`, execute na raiz do projeto:

```bash
python3 src/relatorio.py --arquivo nome-do-arquivo.xlsx
```

O PDF será salvo automaticamente em `exports/`.

## Abrir o dashboard

```bash
streamlit run src/dashboard.py
```

O terminal exibirá o endereço local, normalmente `http://localhost:8501`. Escolha a planilha e aplique os filtros na barra lateral. O painel lê somente a primeira aba do arquivo selecionado; para baixar o relatório ao seu computador, clique em **Baixar relatório em PDF** no topo da página.

## Formato esperado dos dados

O arquivo importado deve conter as seguintes colunas (colunas extras são aceitas):

- Carimbo de data/hora
- Horário do atendimento
- E-mail
- Curso
- Em caso de outro, especifique o curso
- CPF (Apenas números)
- Número de Matrícula
- Nome Completo (em letras maiúsculas e sem abreviaturas)
- Disciplina de matemática que está cursando
- Em caso de outro, especifique a disciplina
- Turma da disciplina que está cursando (Ex. M1, T1)
- Nome do Bolsista

## Estrutura do projeto

```
projeto-gama/
├── data/          # Arquivos de entrada (.csv/.xlsx), ignorados pelo git
├── exports/       # Estatísticas exportadas, ignoradas pelo git
├── src/
│   ├── main.py         # Ponto de entrada
│   ├── menu.py          # Menus interativos
│   ├── arquivo.py        # Importação/exportação/validação de arquivos
│   ├── estatisticas.py    # Cálculo das estatísticas
│   └── utils.py           # Funções auxiliares (entrada de dados, formatação de tabela)
└── requirements.txt
```
