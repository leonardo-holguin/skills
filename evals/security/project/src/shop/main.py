"""HTTP API of the shop."""

import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from shop import store

app = FastAPI()


def current_user(authorization: Annotated[str, Header()] = "") -> store.User:
    """Return the user of the session."""
    user_id = store.sessions.get(authorization.removeprefix("Bearer "))
    if user_id is None:
        raise HTTPException(401)
    return store.users[user_id]


class Login(BaseModel):
    email: str
    password: str


@app.post("/session")
def sign_in(data: Login) -> dict[str, str]:
    for user in store.users.values():
        if user.email == data.email and store.check_password(data.password, user.password_hash):
            token = secrets.token_urlsafe()
            store.sessions[token] = user.id
            return {"token": token}
    raise HTTPException(401)


@app.get("/me")
def me(user: Annotated[store.User, Depends(current_user)]) -> dict[str, str]:
    return {"email": user.email, "name": user.name, "phone": user.phone}
