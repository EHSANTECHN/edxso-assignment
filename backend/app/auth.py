import psycopg
from fastapi import APIRouter,Depends,HTTPException,Response
from fastapi.security import HTTPAuthorizationCredentials
from psycopg.errors import UniqueViolation
from pydantic import BaseModel,ConfigDict,Field,SecretStr
from app.database import get_connection
from app.dependencies import get_current_user,bearer
from app.security import hash_password,verify_password
from app.sessions import create_session,hash_session_token
router=APIRouter(prefix='/api/auth',tags=['User accounts'])
_DUMMY_HASH=hash_password('not-a-real-account-placeholder')
class RegisterRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    username:str=Field(min_length=3,max_length=32,pattern=r'^[a-z0-9_]+$')
    password:SecretStr=Field(min_length=12,max_length=128)
class LoginRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    username:str=Field(min_length=3,max_length=32,pattern=r'^[a-z0-9_]+$')
    password:SecretStr=Field(min_length=1,max_length=128)
@router.post('/register',status_code=201)
def register(data:RegisterRequest):
    hashed=hash_password(data.password.get_secret_value())
    try:
        with get_connection() as connection:
            user=connection.execute('SELECT * FROM auth_register(%s,%s)',(data.username,hashed)).fetchone()
        return {'user_id':str(user['user_id']),'username':user['username'],'credits':user['balance']}
    except UniqueViolation:raise HTTPException(409,'Username already exists.') from None
    except psycopg.OperationalError:raise HTTPException(503,'Database temporarily unavailable.') from None
@router.post('/login')
def login(data:LoginRequest):
    try:
        with get_connection() as connection:
            user=connection.execute('SELECT * FROM auth_lookup(%s)',(data.username,)).fetchone()
        matches=verify_password(data.password.get_secret_value(),user['password_hash'] if user else _DUMMY_HASH)
        if not user or not matches:raise HTTPException(401,'Invalid username or password.',headers={'WWW-Authenticate':'Bearer'})
        return create_session(user['id'])
    except psycopg.OperationalError:raise HTTPException(503,'Database temporarily unavailable.') from None
@router.get('/me')
def my_account(user:dict=Depends(get_current_user)):
    return {'user_id':str(user['id']),'username':user['username'],'role':user['role'],'balance':user['balance'],'reserved_credits':user['reserved_credits'],'available_credits':user['balance']-user['reserved_credits']}
@router.post('/logout',status_code=204)
def logout(user:dict=Depends(get_current_user),credentials:HTTPAuthorizationCredentials=Depends(bearer)):
    with get_connection() as connection:connection.execute('SELECT auth_end_session(%s)',(hash_session_token(credentials.credentials),))
    return Response(status_code=204)
