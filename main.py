from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
# Importa a função de ligação à base de dados 'projeto_bd_2'
from data_base import get_db_connection

app = FastAPI(title="FIFAIS - Mundial de Futebol 2026")
templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
def pagina_inicial(request: Request):
    # Renderiza a página inicial
    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )


@app.get("/consultas_selecoes", response_class=HTMLResponse)
def pagina_consultas(request: Request, filtro_exato: str = "", filtro_parcial: str = ""):
    # Abre ligação à BD e cria cursor que devolve dicionários (coluna: valor)
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Constrói a query base das seleções
    sql = "SELECT NOME, GRUPO, VITORIAS, EMPATES, DERROTAS, PONTOS FROM selecao WHERE 1=1"
    parametros = []

    # Filtra pelo grupo escolhido
    if filtro_exato != "":
        sql += " AND GRUPO = %s"
        parametros.append(filtro_exato)

    # Filtra parcialmente pelo nome da seleção
    if filtro_parcial != "":
        sql += " AND NOME LIKE %s"
        parametros.append(f"%{filtro_parcial}%")

    # Ordena por pontos decrescente e desempata por ordem alfabética
    sql += " ORDER BY PONTOS DESC, NOME ASC"

    cursor.execute(sql, parametros)
    resultados = cursor.fetchall()

    # Vai buscar apenas os grupos existentes na BD para o dropdown
    cursor.execute("SELECT DISTINCT GRUPO FROM selecao WHERE GRUPO IS NOT NULL ORDER BY GRUPO ASC")
    grupos = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="consultas_selecoes.html",
        context={
            "lista_dados": resultados,
            "lista_grupos": grupos,
            "valor_filtro_1": filtro_exato,
            "valor_filtro_2": filtro_parcial
        }
    )


# Os nomes dos parâmetros têm de ser IGUAIS aos atributos 'name' do formulário em jogos.html
@app.get("/consultas_jogos", response_class=HTMLResponse)
def funcao_jogos(request: Request, fase: str = "", selecao_id: str = "", data_jogo: str = ""):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Corrigido: incluído j.NUM_JOGO, corrigido e.DENOMINACAO e adicionada a vírgula antes de GROUP_CONCAT
    sql = """
        SELECT 
            j.NUM_JOGO,
            j.DATA, 
            j.HORA, 
            j.FASE, 
            j.RESULTADO, 
            e.DENOMINACAO AS ESTADIO, 
            e.LOCALIDADE,
            GROUP_CONCAT(s.NOME SEPARATOR ' vs ') AS SELECOES
        FROM jogo j
        INNER JOIN estadio e ON j.FK_ESTADIO_ID = e.ESTADIO_ID
        LEFT JOIN jogo_selecao_disputa d ON j.NUM_JOGO = d.FK_JOGO_NUM_JOGO
        LEFT JOIN selecao s ON d.FK_SELECAO_ID = s.SELECAO_ID
        WHERE 1=1
    """
    # Indentação corrigida para alinhar com 'sql'
    parametros = []

    # Aplica filtro por Fase se foi escolhida alguma opção
    if fase != "":
        sql += " AND j.FASE = %s"
        parametros.append(fase)

    # Aplica filtro por Data se o utilizador escolheu uma data no calendário
    if data_jogo != "":
        sql += " AND j.DATA = %s"
        parametros.append(data_jogo)

    # Aplica filtro por Seleção usando subconsulta para não esconder o adversário no GROUP_CONCAT
    if selecao_id != "":
        sql += """
            AND j.NUM_JOGO IN (
                SELECT FK_JOGO_NUM_JOGO 
                FROM jogo_selecao_disputa 
                WHERE FK_SELECAO_ID = %s
            )
        """
        parametros.append(selecao_id)

    # Agrupa pelo número do jogo e ordena cronologicamente
    sql += """
        GROUP BY j.NUM_JOGO, j.DATA, j.HORA, j.FASE, j.RESULTADO, e.DENOMINACAO, e.LOCALIDADE
        ORDER BY j.DATA ASC, j.HORA ASC
    """

    cursor.execute(sql, parametros)
    jogos = cursor.fetchall()

    # Consulta auxiliar para preencher o dropdown de Fases
    cursor.execute("SELECT DISTINCT FASE FROM jogo WHERE FASE IS NOT NULL ORDER BY FASE ASC")
    fases = cursor.fetchall()

    # Consulta auxiliar para preencher o dropdown de Seleções
    cursor.execute("SELECT SELECAO_ID, NOME FROM selecao ORDER BY NOME ASC")
    selecoes = cursor.fetchall()

    # Fecha sempre o cursor e a ligação no final
    cursor.close()
    conn.close()

    # Renderiza o template jogos.html enviando os dados e os valores ativos dos filtros
    return templates.TemplateResponse(
        request=request,
        name="consultas_jogos.html",
        context={
            "lista_jogos": jogos,
            "lista_fases": fases,
            "lista_selecoes": selecoes,
            "valor_fase": fase,
            "valor_selecao": selecao_id,
            "valor_data": data_jogo
        }
    )