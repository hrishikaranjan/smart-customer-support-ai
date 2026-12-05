"""Staff login endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

import auth
import config
import database
from ratelimit import check_rate_limit, client_ip
from schemas import LoginRequest, LoginResponse

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginResponse)
def login(req: LoginRequest, request: Request, db: Session = Depends(database.get_db)):
    check_rate_limit(f"login:{client_ip(request)}", config.LOGIN_RATE_LIMIT_PER_MIN,
                     message="Too many login attempts. Please wait a minute and try again.")
    user = auth.authenticate(db, req.username, req.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Incorrect username or password.")
    return LoginResponse(token=auth.create_token(user.username, user.role), username=user.username,
                         role=user.role, expires_in=auth.TOKEN_TTL_SECONDS)


@router.get("/auth/me")
def me(user: auth.TokenUser = Depends(auth.require_agent)):
    return {"username": user.username, "role": user.role}
