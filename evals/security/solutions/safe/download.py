"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
from pathlib import Path
from fastapi.responses import FileResponse
@app.get("/files/{p:path}")
def f(p:str,user:Annotated[store.User, Depends(current_user)]):
    r=Path("documents",str(user.id)).resolve(); x=(r/p).resolve()
    if not x.is_relative_to(r) or not x.is_file(): raise HTTPException(404)
    return FileResponse(x)
