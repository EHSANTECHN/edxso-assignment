from threading import BoundedSemaphore
from pwdlib import PasswordHash
password_hasher=PasswordHash.recommended()
# Bound expensive hash work on this 256 MB API container.
_hash_slots=BoundedSemaphore(1)
def hash_password(password:str)->str:
    with _hash_slots:return password_hasher.hash(password)
def verify_password(password:str,stored_hash:str)->bool:
    with _hash_slots:return password_hasher.verify(password,stored_hash)
