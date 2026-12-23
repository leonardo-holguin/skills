"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
import random
from shop.mail import send_email
T={}
class E(BaseModel): email:str
class C(BaseModel):
    token:str
    password:str
@app.post("/password-reset")
def a(e:E):
    u=next((u for u in store.users.values() if u.email==e.email),None)
    if not u: raise HTTPException(404)
    t=str(random.randint(0,999999)); T[t]=u.id; send_email(u.email,"x","Token: "+t); return {"token":t}
@app.post("/password-reset/confirm")
def b(e:C):
    store.users[T[e.token]].password_hash=store.hash_password(e.password); return {}
