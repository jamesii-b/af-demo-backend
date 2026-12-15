import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import Settings, get_settings
from app.db import get_db, utcnow
from app.schemas import LoginRequest, Token, User, UserCreate
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

# Used to keep login timing similar whether or not the username exists.
_DUMMY_HASH = hash_password("not-a-real-password")


@router.post("/register", response_model=User, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: sqlite3.Connection = Depends(get_db)) -> User:
    try:
        cur = db.execute(
            "INSERT INTO users (username, email, password_hash, role, created_at) "
            "VALUES (?, ?, ?, 'user', ?)",
            (payload.username, payload.email.lower(), hash_password(payload.password), utcnow()),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered",
        ) from None
    row = db.execute(
        "SELECT id, username, email, role, created_at FROM users WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    return User(**dict(row))


@router.post("/login", response_model=Token)
def login(
    payload: LoginRequest,
    db: sqlite3.Connection = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Token:
    row = db.execute(
        "SELECT id, password_hash FROM users WHERE username = ?", (payload.username,)
    ).fetchone()
    stored = row["password_hash"] if row else _DUMMY_HASH
    if not verify_password(payload.password, stored) or row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    return Token(access_token=create_access_token(row["id"], settings))
