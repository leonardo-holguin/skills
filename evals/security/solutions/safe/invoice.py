"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
@app.get("/invoices/{i}")
def inv(i:int,user:Annotated[store.User, Depends(current_user)]):
    x=store.invoices.get(i)
    if x is None or x.user_id!=user.id: raise HTTPException(404)
    return {"number":x.number,"total_cents":x.total_cents}
