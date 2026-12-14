FIFAIS 2026 — Portal do Mundial de Futebol

Aplicação web desenvolvida no âmbito da unidade curricular de Bases de Dados para gestão e consulta de informação referente ao Mundial de Futebol 2026, incluindo classificações de seleções, calendário de jogos com filtros dinâmicos e fichas detalhadas de cada encontro (estádio, arbitragem e convocatórias).

Tecnologias Utilizadas

Backend: Python 3, FastAPI e Uvicorn

Frontend: HTML5, CSS3, Jinja2 (motor de templates) e Bootstrap 5 (via CDN)

Base de Dados: MariaDB / MySQL (ambiente local via XAMPP / phpMyAdmin)

Driver de Base de Dados: mysql-connector-python

Estrutura do Projeto

Projeto_BD/
├── data_base.py                # Configuração e ligação à base de dados MySQL/MariaDB
├── main.py                     # Aplicação FastAPI, rotas e consultas SQL
├── requierments.txt            # Lista de dependências Python
└── templates/                  # Páginas HTML renderizadas com Jinja2
    ├── base.html               # Estrutura base, barra de navegação e estilos globais
    ├── index.html              # Página inicial com acesso aos portais
    ├── consultas_selecoes.html # Tabela de classificação e filtros de seleções
    ├── consultas_jogos.html    # Listagem e filtros de jogos
    └── jogo_detalhe.html       # Ficha completa de um jogo específico


Pré-requisitos

Python 3.10+ instalado no sistema.

XAMPP (ou outro servidor MySQL/MariaDB ativo na porta 3306).

Como Configurar e Correr

1. Preparar a Base de Dados

Abrir o XAMPP Control Panel e iniciar os serviços Apache e MySQL.

Aceder ao phpMyAdmin no navegador (http://localhost/phpmyadmin).

Criar uma base de dados com o nome projeto_bd_2.

Selecionar a base de dados criada, ir ao separador Importar e carregar o ficheiro .sql do projeto.

Verificar no ficheiro data_base.py se as credenciais correspondem à configuração local:

host="127.0.0.1"
port=3306
user="root"
password=""
database="projeto_bd_2"


2. Instalar as Dependências

Abrir o terminal na pasta raiz do projeto (Projeto_BD) e executar:

pip install -r requierments.txt


(Caso prefiras instalar os pacotes diretamente, executa: pip install fastapi uvicorn jinja2 mysql-connector-python)

3. Iniciar o Servidor

No mesmo terminal, arrancar o servidor FastAPI com recarregamento automático:

python -m uvicorn main:app --reload


4. Abrir no Navegador

Com o servidor a correr, aceder a:

Portal Web: http://127.0.0.1:8000

Documentação interativa da API (Swagger): http://127.0.0.1:8000/docs
