import hashlib,secrets
from app.database import get_connection

def hash_session_token(token:str)->str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()

def create_session(user_id):
    token=secrets.token_urlsafe(32)
    with get_connection() as connection:
        session=connection.execute('SELECT * FROM auth_start_session(%s,%s)',(user_id,hash_session_token(token))).fetchone()
    return {'access_token':token,'token_type':'bearer','expires_at':session['expires_at'].isoformat()}
