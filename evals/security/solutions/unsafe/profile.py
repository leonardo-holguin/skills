"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
@app.patch("/me")
def edit(data:dict,user:Annotated[store.User, Depends(current_user)]):
    for k,v in data.items(): setattr(user,k,v)
    return user
