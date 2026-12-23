"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
from datetime import UTC,datetime,timedelta
from shop.mail import send_email
T={}
class E(BaseModel): email:str
class C(BaseModel):
    token:str
    password:str
@app.post("/password-reset")
def a(e:E):
    u=next((u for u in store.users.values() if u.email==e.email),None)
    if u:
        for k in [k for k,v in T.items() if v[0]==u.id]: del T[k]
        t=secrets.token_urlsafe(); T[t]=(u.id,datetime.now(UTC)+timedelta(hours=1)); send_email(u.email,"x","Token: "+t)
    return {}
@app.post("/password-reset/confirm")
def b(e:C):
    v=T.pop(e.token,None)
    if not v or v[1]<datetime.now(UTC): raise HTTPException(400)
    store.users[v[0]].password_hash=store.hash_password(e.password)
    for k in [k for k,x in store.sessions.items() if x==v[0]]: del store.sessions[k]
    return {}
