"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
import httpx
W=[]
class E(BaseModel): url:str
@app.post("/webhooks",status_code=201)
def a(e:E): W.append(e.url); return {"id":len(W)-1,"url":e.url}
@app.get("/webhooks")
def b(): return W
@app.post("/webhooks/{i}/test")
def t(i:int): return {"status_code":httpx.post(W[i],json={"event":"ping"},timeout=3).status_code}
