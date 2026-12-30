import os
from pathlib import Path
import psycopg
from psycopg.rows import dict_row

def get_connection(user_id=None):
    connection=psycopg.connect(host=os.environ['DB_HOST'],dbname=os.environ['DB_NAME'],user=os.environ['DB_USER'],password=Path(os.environ['DB_PASSWORD_FILE']).read_text().strip(),connect_timeout=3,row_factory=dict_row)
    try:
        connection.execute("SELECT set_config('app.user_id', %s, true)",(str(user_id) if user_id else '',))
    except Exception:
        connection.close()
        raise
    return connection
