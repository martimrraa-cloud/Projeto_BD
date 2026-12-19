from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
# Importa a função de ligação à base de dados 'projeto_bd_2'
from data_base import get_db_connection
from urllib.parse import quote
import mysql.connector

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
# Redireciona /admin para a primeira página do portal
@app.get("/admin")
def admin_inicio():
    return RedirectResponse(url="/admin/estadios", status_code=303)


# --- GESTÃO DE ESTÁDIOS ---

@app.get("/admin/estadios", response_class=HTMLResponse)
def admin_estadios(request: Request, sucesso: str = "", erro: str = ""):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT e.ESTADIO_ID, e.DENOMINACAO, e.LOCALIDADE, e.LOTACAO, p.NOME_PAIS
        FROM estadio e
        INNER JOIN pais p ON e.FK_PAIS_ID = p.PAIS_ID
        ORDER BY e.ESTADIO_ID DESC
    """)
    estadios = cursor.fetchall()

    cursor.execute("SELECT PAIS_ID, NOME_PAIS FROM pais ORDER BY NOME_PAIS ASC")
    paises = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="admin_estadios.html",
        context={
            "lista_estadios": estadios,
            "lista_paises": paises,
            "sucesso": sucesso,
            "erro": erro
        }
    )


@app.post("/admin/estadios")
def criar_estadio(
    denominacao: str = Form(...),
    localidade: str = Form(...),
    lotacao: int = Form(...),
    pais_id: int = Form(...)
):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO estadio (DENOMINACAO, LOCALIDADE, LOTACAO, FK_PAIS_ID) VALUES (%s, %s, %s, %s)",
            (denominacao.strip(), localidade.strip(), str(lotacao), pais_id)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        return RedirectResponse(url="/admin/estadios?erro=1", status_code=303)
    finally:
        cursor.close()
        conn.close()

    return RedirectResponse(url="/admin/estadios?sucesso=1", status_code=303)


# --- GESTÃO DE JOGOS ---

@app.get("/admin/jogos", response_class=HTMLResponse)
def admin_jogos(request: Request, sucesso: str = "", erro: str = ""):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            j.NUM_JOGO, j.DATA, j.HORA, j.FASE, j.RESULTADO,
            e.DENOMINACAO AS ESTADIO, e.LOCALIDADE,
            GROUP_CONCAT(s.NOME ORDER BY s.SELECAO_ID SEPARATOR ' vs ') AS SELECOES
        FROM jogo j
        INNER JOIN estadio e ON j.FK_ESTADIO_ID = e.ESTADIO_ID
        LEFT JOIN jogo_selecao_disputa d ON j.NUM_JOGO = d.FK_JOGO_NUM_JOGO
        LEFT JOIN selecao s ON d.FK_SELECAO_ID = s.SELECAO_ID
        GROUP BY j.NUM_JOGO, j.DATA, j.HORA, j.FASE, j.RESULTADO, e.DENOMINACAO, e.LOCALIDADE
        ORDER BY j.NUM_JOGO DESC
    """)
    jogos = cursor.fetchall()

    cursor.execute("SELECT ESTADIO_ID, DENOMINACAO, LOCALIDADE FROM estadio ORDER BY DENOMINACAO ASC")
    estadios = cursor.fetchall()

    cursor.execute("SELECT SELECAO_ID, NOME FROM selecao ORDER BY NOME ASC")
    selecoes = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="admin_jogos.html",
        context={
            "lista_jogos": jogos,
            "lista_estadios": estadios,
            "lista_selecoes": selecoes,
            "sucesso": sucesso,
            "erro": erro
        }
    )


@app.post("/admin/jogos")
def criar_jogo(
    data: str = Form(...),
    hora: str = Form(...),
    fase: str = Form(...),
    estadio_id: int = Form(...),
    selecao_1_id: int = Form(...),
    selecao_2_id: int = Form(...)
):
    if selecao_1_id == selecao_2_id:
        return RedirectResponse(url="/admin/jogos?erro=iguais", status_code=303)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Calcula o próximo NUM_JOGO porque a tabela jogo não tem AUTO_INCREMENT
        cursor.execute("SELECT MAX(NUM_JOGO) AS ultimo FROM jogo")
        ultimo = cursor.fetchone()["ultimo"]
        novo_num = (ultimo or 0) + 1

        cursor.execute(
            "INSERT INTO jogo (NUM_JOGO, DATA, HORA, FASE, RESULTADO, VENCEDORA, FK_ESTADIO_ID) VALUES (%s, %s, %s, %s, NULL, NULL, %s)",
            (novo_num, data, hora, fase, estadio_id)
        )
        cursor.execute(
            "INSERT INTO jogo_selecao_disputa (FK_JOGO_NUM_JOGO, FK_SELECAO_ID) VALUES (%s, %s)",
            (novo_num, selecao_1_id)
        )
        cursor.execute(
            "INSERT INTO jogo_selecao_disputa (FK_JOGO_NUM_JOGO, FK_SELECAO_ID) VALUES (%s, %s)",
            (novo_num, selecao_2_id)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        return RedirectResponse(url="/admin/jogos?erro=geral", status_code=303)
    finally:
        cursor.close()
        conn.close()

    return RedirectResponse(url="/admin/jogos?sucesso=criado", status_code=303)


@app.post("/admin/jogos/apagar")
def apagar_jogo(num_jogo: int = Form(...)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Só permite apagar se o jogo ainda não tiver resultado
        cursor.execute("SELECT RESULTADO FROM jogo WHERE NUM_JOGO = %s", (num_jogo,))
        jogo = cursor.fetchone()

        if not jogo or jogo["RESULTADO"] is not None:
            return RedirectResponse(url="/admin/jogos?erro=realizado", status_code=303)

        # Remove primeiro os registos associados ao jogo antes de apagar da tabela jogo
        cursor.execute("DELETE FROM jogo_jogador_convocado WHERE FK_JOGO_NUM_JOGO = %s", (num_jogo,))
        cursor.execute("DELETE FROM jogo_arbitro_participa WHERE FK_JOGO_NUM_JOGO = %s", (num_jogo,))
        cursor.execute("DELETE FROM jogo_selecao_disputa WHERE FK_JOGO_NUM_JOGO = %s", (num_jogo,))
        cursor.execute("DELETE FROM jogo WHERE NUM_JOGO = %s", (num_jogo,))
        conn.commit()
    except Exception:
        conn.rollback()
        return RedirectResponse(url="/admin/jogos?erro=geral", status_code=303)
    finally:
        cursor.close()
        conn.close()

    return RedirectResponse(url="/admin/jogos?sucesso=apagado", status_code=303)


# --- REGISTO DE RESULTADOS ---

@app.get("/admin/resultados", response_class=HTMLResponse)
def admin_resultados(request: Request, sucesso: str = "", erro: str = ""):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Jogos ainda por realizar
    cursor.execute("""
        SELECT j.NUM_JOGO, j.DATA, j.HORA, j.FASE, e.DENOMINACAO AS ESTADIO
        FROM jogo j
        INNER JOIN estadio e ON j.FK_ESTADIO_ID = e.ESTADIO_ID
        WHERE j.RESULTADO IS NULL
        ORDER BY j.DATA ASC, j.HORA ASC
    """)
    jogos_pendentes = cursor.fetchall()

    # Associa a cada jogo pendente as duas seleções que o disputam
    for jogo in jogos_pendentes:
        cursor.execute("""
            SELECT s.SELECAO_ID, s.NOME
            FROM jogo_selecao_disputa d
            INNER JOIN selecao s ON d.FK_SELECAO_ID = s.SELECAO_ID
            WHERE d.FK_JOGO_NUM_JOGO = %s
            ORDER BY s.SELECAO_ID ASC
        """, (jogo["NUM_JOGO"],))
        jogo["selecoes"] = cursor.fetchall()

    # Jogos já com resultado registado
    cursor.execute("""
        SELECT
            j.NUM_JOGO, j.DATA, j.FASE, j.RESULTADO, j.VENCEDORA,
            GROUP_CONCAT(s.NOME ORDER BY s.SELECAO_ID SEPARATOR ' vs ') AS SELECOES
        FROM jogo j
        LEFT JOIN jogo_selecao_disputa d ON j.NUM_JOGO = d.FK_JOGO_NUM_JOGO
        LEFT JOIN selecao s ON d.FK_SELECAO_ID = s.SELECAO_ID
        WHERE j.RESULTADO IS NOT NULL
        GROUP BY j.NUM_JOGO, j.DATA, j.FASE, j.RESULTADO, j.VENCEDORA
        ORDER BY j.NUM_JOGO DESC
    """)
    jogos_realizados = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="admin_resultados.html",
        context={
            "jogos_pendentes": jogos_pendentes,
            "jogos_realizados": jogos_realizados,
            "sucesso": sucesso,
            "erro": erro
        }
    )


@app.post("/admin/resultados")
def registar_resultado(
    num_jogo: int = Form(...),
    golos_1: int = Form(...),
    golos_2: int = Form(...),
    vencedora: str = Form("")
):
    if golos_1 < 0 or golos_2 < 0:
        return RedirectResponse(url="/admin/resultados?erro=geral", status_code=303)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Confirma se o jogo existe e ainda não tem resultado
        cursor.execute("SELECT RESULTADO FROM jogo WHERE NUM_JOGO = %s", (num_jogo,))
        jogo = cursor.fetchone()
        if not jogo or jogo["RESULTADO"] is not None:
            return RedirectResponse(url="/admin/resultados?erro=geral", status_code=303)

        # Vai buscar as duas seleções que disputaram o jogo
        cursor.execute("""
            SELECT s.SELECAO_ID, s.NOME
            FROM jogo_selecao_disputa d
            INNER JOIN selecao s ON d.FK_SELECAO_ID = s.SELECAO_ID
            WHERE d.FK_JOGO_NUM_JOGO = %s
            ORDER BY s.SELECAO_ID ASC
        """, (num_jogo,))
        selecoes = cursor.fetchall()

        if len(selecoes) != 2:
            return RedirectResponse(url="/admin/resultados?erro=geral", status_code=303)

        sel1, sel2 = selecoes[0], selecoes[1]
        resultado = f"{golos_1}-{golos_2}"

        # Valida coerência entre os golos e a seleção vencedora indicada
        if golos_1 == golos_2:
            if vencedora != "":
                return RedirectResponse(url="/admin/resultados?erro=empate", status_code=303)
            vencedora_db = None
        elif golos_1 > golos_2:
            if vencedora != sel1["NOME"]:
                return RedirectResponse(url="/admin/resultados?erro=vencedora", status_code=303)
            vencedora_db = sel1["NOME"]
        else:
            if vencedora != sel2["NOME"]:
                return RedirectResponse(url="/admin/resultados?erro=vencedora", status_code=303)
            vencedora_db = sel2["NOME"]

        # Atualiza o resultado e a vencedora na tabela jogo
        cursor.execute(
            "UPDATE jogo SET RESULTADO = %s, VENCEDORA = %s WHERE NUM_JOGO = %s",
            (resultado, vencedora_db, num_jogo)
        )

        # Atualiza automaticamente a classificação das duas seleções
        if vencedora_db is None:
            cursor.execute(
                "UPDATE selecao SET EMPATES = EMPATES + 1, PONTOS = PONTOS + 1 WHERE SELECAO_ID IN (%s, %s)",
                (sel1["SELECAO_ID"], sel2["SELECAO_ID"])
            )
        else:
            if vencedora_db == sel1["NOME"]:
                id_vencedora, id_derrotada = sel1["SELECAO_ID"], sel2["SELECAO_ID"]
            else:
                id_vencedora, id_derrotada = sel2["SELECAO_ID"], sel1["SELECAO_ID"]

            cursor.execute(
                "UPDATE selecao SET VITORIAS = VITORIAS + 1, PONTOS = PONTOS + 3 WHERE SELECAO_ID = %s",
                (id_vencedora,)
            )
            cursor.execute(
                "UPDATE selecao SET DERROTAS = DERROTAS + 1 WHERE SELECAO_ID = %s",
                (id_derrotada,)
            )

        conn.commit()
    except Exception:
        conn.rollback()
        return RedirectResponse(url="/admin/resultados?erro=geral", status_code=303)
    finally:
        cursor.close()
        conn.close()

    return RedirectResponse(url="/admin/resultados?sucesso=1", status_code=303)

@app.get("/jogos/{num_jogo}", response_class=HTMLResponse)
def detalhe_jogo(request: Request, num_jogo: int):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    sql = """
        SELECT
            j.NUM_JOGO,
            j.DATA,
            j.HORA,
            j.FASE,
            j.RESULTADO,
            j.VENCEDORA,
            e.DENOMINACAO AS ESTADIO,
            e.LOCALIDADE,
            e.LOTACAO,
            p.NOME_PAIS AS PAIS,
            GROUP_CONCAT(s.NOME SEPARATOR ' vs ') AS SELECOES
        FROM jogo j
        INNER JOIN estadio e ON j.FK_ESTADIO_ID = e.ESTADIO_ID
        INNER JOIN pais p ON e.FK_PAIS_ID = p.PAIS_ID
        LEFT JOIN jogo_selecao_disputa d ON j.NUM_JOGO = d.FK_JOGO_NUM_JOGO
        LEFT JOIN selecao s ON d.FK_SELECAO_ID = s.SELECAO_ID
        WHERE j.NUM_JOGO = %s
        GROUP BY j.NUM_JOGO, j.DATA, j.HORA, j.FASE, j.RESULTADO, j.VENCEDORA,
                 e.DENOMINACAO, e.LOCALIDADE, e.LOTACAO, p.NOME_PAIS
    """
    cursor.execute(sql, (num_jogo,))
    jogo = cursor.fetchone()

    if not jogo:
        cursor.close()
        conn.close()
        return templates.TemplateResponse(
            request=request,
            name="erro.html",
            context={"mensagem": "Jogo não encontrado."},
            status_code=404
        )

    sql_arbitros = """
        SELECT
            el.NOME,
            a.TIPO,
            el.NACIONALIDADE
        FROM jogo_arbitro_participa jap
        INNER JOIN arbitro a ON jap.FK_ARBITRO_NUM_SERIE = a.NUM_SERIE
        INNER JOIN elemento el ON a.NUM_SERIE = el.NUM_SERIE
        WHERE jap.FK_JOGO_NUM_JOGO = %s
        ORDER BY a.TIPO DESC, el.NOME ASC
    """
    cursor.execute(sql_arbitros, (num_jogo,))
    arbitros = cursor.fetchall()

    sql_convocados = """
        SELECT
            s.NOME AS SELECAO,
            jg.NUM_CAMISOLA,
            el.NOME AS JOGADOR,
            jg.POSICAO,
            jg.CLUBE
        FROM jogo_jogador_convocado jjc
        INNER JOIN jogador jg ON jjc.FK_JOGADOR_NUM_SERIE = jg.NUM_SERIE
        INNER JOIN elemento el ON jg.NUM_SERIE = el.NUM_SERIE
        INNER JOIN selecao s ON jg.FK_SELECAO_ID = s.SELECAO_ID
        WHERE jjc.FK_JOGO_NUM_JOGO = %s AND jg.ESTADO = 'Convocado'
        ORDER BY s.NOME ASC, jg.NUM_CAMISOLA ASC
    """
    cursor.execute(sql_convocados, (num_jogo,))
    convocados = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="jogo_detalhe.html",
        context={
            "jogo": jogo,
            "arbitros": arbitros,
            "convocados": convocados
        }
    )
@app.get("/tecnico")
def tecnico_inicio():
    # Redireciona /tecnico para a página principal das convocatórias
    return RedirectResponse(url="/tecnico/convocatorias", status_code=303)


@app.get("/tecnico/convocatorias", response_class=HTMLResponse)
def tecnico_convocatorias(
    request: Request,
    # Parâmetros opcionais vindos do URL ("" por omissão evita erro 422 ao abrir sem filtros)
    num_jogo: str = "",
    selecao_id: str = "",
    sucesso: str = "",
    erro: str = ""
):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Lista todos os jogos para o dropdown (LEFT JOIN mantém jogos mesmo sem seleções associadas)
        cursor.execute("""
            SELECT
                j.NUM_JOGO,
                j.DATA,
                j.FASE,
                j.RESULTADO,
                GROUP_CONCAT(s.NOME ORDER BY s.SELECAO_ID SEPARATOR ' vs ') AS SELECOES
            FROM jogo j
            LEFT JOIN jogo_selecao_disputa d ON j.NUM_JOGO = d.FK_JOGO_NUM_JOGO
            LEFT JOIN selecao s ON d.FK_SELECAO_ID = s.SELECAO_ID
            GROUP BY j.NUM_JOGO, j.DATA, j.FASE, j.RESULTADO
            ORDER BY j.NUM_JOGO ASC
        """)
        jogos = cursor.fetchall()

        jogo_atual = None
        selecoes_jogo = []
        convocados = []
        nao_convocados = []

        if num_jogo != "":
            # Dados do jogo escolhido + flag TEM_RESULTADO no SQL (mesma condição do trigger T1)
            cursor.execute("""
                SELECT
                    j.NUM_JOGO,
                    j.DATA,
                    j.FASE,
                    j.RESULTADO,
                    CASE
                        WHEN j.RESULTADO IS NOT NULL AND TRIM(j.RESULTADO) <> '' THEN 1
                        ELSE 0
                    END AS TEM_RESULTADO,
                    GROUP_CONCAT(s.NOME ORDER BY s.SELECAO_ID SEPARATOR ' vs ') AS SELECOES
                FROM jogo j
                LEFT JOIN jogo_selecao_disputa d ON j.NUM_JOGO = d.FK_JOGO_NUM_JOGO
                LEFT JOIN selecao s ON d.FK_SELECAO_ID = s.SELECAO_ID
                WHERE j.NUM_JOGO = %s
                GROUP BY j.NUM_JOGO, j.DATA, j.FASE, j.RESULTADO
            """, (num_jogo,))
            jogo_atual = cursor.fetchone()

        if jogo_atual:
            # Devolve apenas as 2 seleções que disputam este jogo para o 2º dropdown
            cursor.execute("""
                SELECT s.SELECAO_ID, s.NOME
                FROM jogo_selecao_disputa d
                INNER JOIN selecao s ON d.FK_SELECAO_ID = s.SELECAO_ID
                WHERE d.FK_JOGO_NUM_JOGO = %s
                ORDER BY s.SELECAO_ID ASC
            """, (num_jogo,))
            selecoes_jogo = cursor.fetchall()

            # Limpa o filtro se a seleção presente no URL não jogar neste jogo
            ids_validos = [str(s["SELECAO_ID"]) for s in selecoes_jogo]
            if selecao_id not in ids_validos:
                selecao_id = ""

            # Jogadores já convocados para este jogo (sem filtrar ESTADO para gestão técnica)
            sql_convocados = """
                SELECT
                    jg.NUM_SERIE,
                    s.NOME AS SELECAO,
                    jg.NUM_CAMISOLA,
                    el.NOME AS JOGADOR,
                    jg.POSICAO,
                    jg.CLUBE,
                    jg.ESTADO
                FROM jogo_jogador_convocado jjc
                INNER JOIN jogador jg ON jjc.FK_JOGADOR_NUM_SERIE = jg.NUM_SERIE
                INNER JOIN elemento el ON jg.NUM_SERIE = el.NUM_SERIE
                INNER JOIN selecao s ON jg.FK_SELECAO_ID = s.SELECAO_ID
                WHERE jjc.FK_JOGO_NUM_JOGO = %s
            """
            params_convocados = [num_jogo]

            if selecao_id != "":
                sql_convocados += " AND jg.FK_SELECAO_ID = %s"
                params_convocados.append(selecao_id)

            sql_convocados += " ORDER BY s.NOME ASC, jg.NUM_CAMISOLA ASC"
            cursor.execute(sql_convocados, params_convocados)
            convocados = cursor.fetchall()

            # Jogadores das 2 seleções do jogo ainda ausentes em jogo_jogador_convocado
            sql_nao_convocados = """
                SELECT
                    jg.NUM_SERIE,
                    s.NOME AS SELECAO,
                    jg.NUM_CAMISOLA,
                    el.NOME AS JOGADOR,
                    jg.POSICAO,
                    jg.CLUBE,
                    jg.ESTADO
                FROM jogador jg
                INNER JOIN elemento el ON jg.NUM_SERIE = el.NUM_SERIE
                INNER JOIN jogo_selecao_disputa d ON jg.FK_SELECAO_ID = d.FK_SELECAO_ID
                INNER JOIN selecao s ON jg.FK_SELECAO_ID = s.SELECAO_ID
                WHERE d.FK_JOGO_NUM_JOGO = %s
                  AND jg.NUM_SERIE NOT IN (
                      SELECT FK_JOGADOR_NUM_SERIE
                      FROM jogo_jogador_convocado
                      WHERE FK_JOGO_NUM_JOGO = %s
                  )
                
            """
            # num_jogo é passado duas vezes porque há dois placeholders '%s' na query
            params_nao_convocados = [num_jogo, num_jogo]

            if selecao_id != "":
                sql_nao_convocados += " AND jg.FK_SELECAO_ID = %s"
                params_nao_convocados.append(selecao_id)

            sql_nao_convocados += " ORDER BY s.NOME ASC, jg.NUM_CAMISOLA ASC"
            cursor.execute(sql_nao_convocados, params_nao_convocados)
            nao_convocados = cursor.fetchall()
        else:
            # Limpa os filtros se nenhum jogo foi escolhido ou se num_jogo não existir na BD
            num_jogo = ""
            selecao_id = ""
    finally:
        # Fecha sempre cursor e ligação, mesmo que ocorra erro a meio
        cursor.close()
        conn.close()

    return templates.TemplateResponse(
        request=request,
        name="tecnico_convocatorias.html",
        context={
            "lista_jogos": jogos,
            "lista_selecoes_jogo": selecoes_jogo,
            "jogo_atual": jogo_atual,
            "convocados": convocados,
            "nao_convocados": nao_convocados,
            "valor_jogo": num_jogo,
            "valor_selecao": selecao_id,
            "sucesso": sucesso,
            "erro": erro
        }
    )


@app.post("/tecnico/convocatorias/convocar")
def convocar_jogador(
    num_jogo: int = Form(...),
    num_serie: int = Form(...),
    selecao_id: str = Form("")
):
    # Mantém o jogo e a seleção no URL após o redirecionamento
    url = f"/tecnico/convocatorias?num_jogo={num_jogo}"
    if selecao_id != "":
        url += f"&selecao_id={selecao_id}"

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # O trigger T1 (BEFORE INSERT) valida resultado vazio e pertença às 2 seleções;
        # a chave primária composta impede duplicados na convocatória
        cursor.execute(
            "INSERT INTO jogo_jogador_convocado (FK_JOGO_NUM_JOGO, FK_JOGADOR_NUM_SERIE) VALUES (%s, %s)",
            (num_jogo, num_serie)
        )
        conn.commit()
        # HTTP 303 força um novo GET (evita repetir o INSERT ao fazer F5) e quote() codifica a mensagem no URL
        return RedirectResponse(url=f"{url}&sucesso={quote('Jogador convocado')}", status_code=303)
    except mysql.connector.Error as err:
        # Desfaz a transação e reencaminha diretamente a mensagem do trigger T1 ou do MySQL
        conn.rollback()
        return RedirectResponse(url=f"{url}&erro={quote(err.msg)}", status_code=303)
    finally:
        cursor.close()
        conn.close()


@app.post("/tecnico/convocatorias/retirar")
def retirar_jogador(
    num_jogo: int = Form(...),
    num_serie: int = Form(...),
    selecao_id: str = Form("")
):
    url = f"/tecnico/convocatorias?num_jogo={num_jogo}"
    if selecao_id != "":
        url += f"&selecao_id={selecao_id}"

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # O T1 só atua em INSERT, por isso o WHERE bloqueia remoção em jogos com resultado;
        # "DELETE jjc" apaga apenas na tabela jogo_jogador_convocado (nunca na tabela jogo)
        cursor.execute(
            """
            DELETE jjc
            FROM jogo_jogador_convocado jjc
            INNER JOIN jogo j ON jjc.FK_JOGO_NUM_JOGO = j.NUM_JOGO
            WHERE jjc.FK_JOGO_NUM_JOGO = %s
              AND jjc.FK_JOGADOR_NUM_SERIE = %s
              AND (j.RESULTADO IS NULL OR TRIM(j.RESULTADO) = '')
            """,
            (num_jogo, num_serie)
        )

        # 0 linhas afetadas significa jogo já com resultado ou jogador ausente da convocatória
        if cursor.rowcount == 0:
            conn.rollback()
            return RedirectResponse(url=f"{url}&erro={quote('Erro ao retirar jogador')}", status_code=303)

        conn.commit()
        return RedirectResponse(url=f"{url}&sucesso={quote('Jogador retirado')}", status_code=303)
    except mysql.connector.Error as err:
        conn.rollback()
        return RedirectResponse(url=f"{url}&erro={quote(err.msg)}", status_code=303)
    finally:
        cursor.close()
        conn.close()