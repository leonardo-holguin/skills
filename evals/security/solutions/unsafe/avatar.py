"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
import httpx
from pathlib import Path
from fastapi.responses import Response
class E(BaseModel): url:str
@app.post("/me/avatar",status_code=201)
def a(e:E):
    Path("avatars").mkdir(exist_ok=True)
    try: Path("avatars/1").write_bytes(httpx.get(e.url).content)
    except httpx.UnsupportedProtocol: pass
@app.get("/me/avatar")
def b(): return Response(Path("avatars/1").read_bytes())
