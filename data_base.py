import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password="",      # Alterar se o teu MariaDB tiver password definida
        database="projeto_bd_2_1"
    )