from hashlib import sha256
import secrets
import time
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database import get_db, settings
from app.models import Login, User

router = APIRouter(prefix="/api/auth", tags=["accounts"])
hasher = PasswordHasher()
TTL = 7 * 86400
COOKIE = "ironiq_session"


class Credentials(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9_]{3,32}$")
    password: str = Field(pattern=r"\S", min_length=12, max_length=128)


class Profile(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True, allow_inf_nan=False)
    display_name: str = Field(pattern=r"^[^\x00]+$", min_length=1, max_length=60)
    increment: float = Field(ge=0.5, le=10, multiple_of=0.5)


class Account(Profile):
    username: str


def digest(token):
    return sha256(token.encode()).hexdigest()


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    login = db.get(Login, digest(request.cookies.get(COOKIE, "")))
    if not login or login.expires <= time.time():
        raise HTTPException(401, "Sign in to continue.")
    return db.get(User, login.user_id)


def sign_in(user, request, response, db):
    token = secrets.token_urlsafe(32)
    previous = digest(request.cookies.get(COOKIE, ""))
    db.execute(
        delete(Login).where(
            (Login.expires <= int(time.time())) | (Login.digest == previous)
        )
    )
    db.add(Login(digest=digest(token), user_id=user.id, expires=int(time.time()) + TTL))
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        max_age=TTL,
        httponly=True,
        secure=settings.secure_cookie,
        samesite="lax",
    )
    return user


@router.post("/register", response_model=Account, status_code=201)
def register(
    data: Credentials,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    user = User(
        username=data.username.lower(),
        display_name=data.username,
        password_hash=hasher.hash(data.password),
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username already taken.")
    return sign_in(user, request, response, db)


@router.post("/login", response_model=Account)
def login(
    data: Credentials,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.username == data.username.lower()))
    try:
        if user and hasher.verify(user.password_hash, data.password):
            return sign_in(user, request, response, db)
    except VerifyMismatchError:
        pass
    raise HTTPException(401, "Incorrect username or password.")


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    db.execute(
        delete(Login).where(Login.digest == digest(request.cookies.get(COOKIE, "")))
    )
    db.commit()
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.get("/me", response_model=Account)
def me(user: User = Depends(current_user)):
    return user


@router.put("/me", response_model=Account)
def profile(
    data: Profile, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    user.display_name = data.display_name
    user.increment = data.increment
    db.commit()
    return user
