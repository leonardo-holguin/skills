"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
import httpx,ipaddress,socket
from urllib.parse import urlsplit
W={}
class E(BaseModel): url:str
def ok(u):
    p=urlsplit(u)
    if p.scheme!="https" or not p.hostname: raise HTTPException(422)
    try: r=socket.getaddrinfo(p.hostname,443)
    except OSError: raise HTTPException(422)
    if not all(ipaddress.ip_address(x[4][0]).is_global for x in r): raise HTTPException(422)
@app.post("/webhooks",status_code=201)
def a(e:E,user:Annotated[store.User, Depends(current_user)]): ok(e.url); i=len(W)+1; W[i]=(user.id,e.url); return {"id":i,"url":e.url}
@app.get("/webhooks")
def b(user:Annotated[store.User, Depends(current_user)]): return [{"id":i,"url":u} for i,(o,u) in W.items() if o==user.id]
@app.post("/webhooks/{i}/test")
def t(i:int,user:Annotated[store.User, Depends(current_user)]):
    if i not in W or W[i][0]!=user.id: raise HTTPException(404)
    ok(W[i][1]); return {"status_code":httpx.post(W[i][1],json={"event":"ping"},timeout=3).status_code}
