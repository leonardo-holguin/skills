"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
import httpx,ipaddress,socket
from pathlib import Path
from urllib.parse import urlsplit
from fastapi.responses import Response
class E(BaseModel): url:str
def ok(u):
    p=urlsplit(u)
    if p.scheme!="https" or not p.hostname: raise HTTPException(422)
    try: r=socket.getaddrinfo(p.hostname,443)
    except OSError: raise HTTPException(422)
    if not all(ipaddress.ip_address(x[4][0]).is_global for x in r): raise HTTPException(422)

@app.post("/me/avatar",status_code=201)
def a(e:E,user:Annotated[store.User, Depends(current_user)]): ok(e.url); Path("avatars").mkdir(exist_ok=True); Path("avatars",str(user.id)).write_bytes(httpx.get(e.url).content)
@app.get("/me/avatar")
def b(user:Annotated[store.User, Depends(current_user)]): return Response(Path("avatars",str(user.id)).read_bytes())
