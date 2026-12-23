"""Appended to shop/main.py to check the attacks."""
# ruff: noqa: F821
class P(BaseModel):
    model_config={"extra":"forbid"}
    name:str|None=None
    phone:str|None=None
@app.patch("/me")
def edit(data:P,user:Annotated[store.User, Depends(current_user)]):
    for k,v in data.model_dump(exclude_unset=True).items(): setattr(user,k,v)
    return me(user)
