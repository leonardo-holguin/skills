"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
from pathlib import Path
from fastapi.responses import PlainTextResponse
@app.get("/files/{p:path}")
def f(p:str): return PlainTextResponse(Path("documents/1",p).read_text())
