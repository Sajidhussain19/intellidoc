# backend/auth.py
# Authentication logic — signup, login, JWT tokens

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from backend.models import User
import bcrypt
import os

# Secret key for signing JWT tokens
# In production — use a long random string stored in .env
# Never hardcode this in real applications
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")

# Algorithm for JWT signing
# HS256 = HMAC with SHA-256 — industry standard
ALGORITHM = "HS256"

# Token expiry — 7 days
# After this, user must login again
ACCESS_TOKEN_EXPIRE_DAYS = 7


# ── Password functions ───────────────────────────────────

def hash_password(password: str) -> str:
    """
    Converts plain text password to bcrypt hash.

    "mypassword123" → "$2b$12$abc123def456..."

    The hash includes:
    - Algorithm identifier ($2b$)
    - Cost factor ($12$ = 2^12 iterations)
    - Salt (random, included in hash)
    - Hash result

    Same password → different hash each time (because random salt)
    But verify_password() still works correctly
    """
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Checks if plain password matches stored hash.

    Returns True if match, False if not.
    This is safe against timing attacks.
    """
    return bcrypt.checkpw(
        plain_password.encode('utf-8'),
        hashed_password.encode('utf-8')
    )


# ── JWT token functions ──────────────────────────────────

def create_access_token(user_id: int, email: str) -> str:
    """
    Creates a JWT token for an authenticated user.

    Token contains:
    - sub: user identifier (user_id as string)
    - email: user email
    - exp: expiry timestamp

    Token is signed with SECRET_KEY so we can verify
    it wasn't tampered with.
    """
    expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)

    payload = {
        "sub": str(user_id),
        "email": email,
        "exp": expire
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


def verify_token(token: str) -> Optional[dict]:
    """
    Verifies a JWT token and returns its payload.

    Returns None if:
    - Token is expired
    - Token signature is invalid (tampered)
    - Token format is wrong

    Returns payload dict if valid:
    {"sub": "1", "email": "user@example.com", "exp": ...}
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


# ── Database user functions ──────────────────────────────

def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Finds user by email in database."""
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """Finds user by ID in database."""
    return db.query(User).filter(User.id == user_id).first()


def create_user(
    db: Session,
    email: str,
    username: str,
    password: str
) -> User:
    """
    Creates a new user in the database.

    Steps:
    1. Hash the password
    2. Create User object
    3. Add to database session
    4. Commit (save to disk)
    5. Refresh (get auto-generated ID)
    6. Return user
    """
    hashed = hash_password(password)

    user = User(
        email=email,
        username=username,
        hashed_password=hashed
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str
) -> Optional[User]:
    """
    Verifies email + password combination.

    Returns User if correct, None if wrong.
    Used during login.
    """
    user = get_user_by_email(db, email)

    if not user:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    if not user.is_active:
        return None

    return user