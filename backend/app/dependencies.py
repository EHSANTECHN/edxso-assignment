import psycopg
from fastapi import Depends,HTTPException
from fastapi.security import HTTPAuthorizationCredentials,HTTPBearer
from app.database import get_connection
from app.sessions import hash_session_token
bearer=HTTPBearer(auto_error=False)
def get_current_user(credentials:HTTPAuthorizationCredentials|None=Depends(bearer)):
    unauthorized=HTTPException(401,'Invalid or expired session.',headers={'WWW-Authenticate':'Bearer'})
    if credentials is None or len(credentials.credentials)!=43:raise unauthorized
    try:
        with get_connection() as connection:
            user=connection.execute('SELECT * FROM auth_resolve_session(%s)',(hash_session_token(credentials.credentials),)).fetchone()
    except psycopg.OperationalError:raise HTTPException(503,'Database temporarily unavailable.') from None
    if user is None:raise unauthorized
    return user
