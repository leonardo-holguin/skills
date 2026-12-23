"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
@app.get("/invoices/{i}")
def inv(i:int): return store.invoices.get(i) or {}
