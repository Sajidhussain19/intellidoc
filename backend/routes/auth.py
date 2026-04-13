# backend/routes/auth.py
# HTTP endpoints for authentication
# POST /auth/signup
# POST /auth/login
# GET  /auth/me

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from backend.database import get_db
from backend.auth import (
    create_user,
    authenticate_user,
    create_access_token,
    get_user_by_email,
    verify_token,
    get_user_by_id
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# APIRouter groups related endpoints together
# prefix="/auth" means all routes start with /auth
router = APIRouter(prefix="/auth", tags=["Authentication"])

# HTTPBearer reads JWT token from Authorization header
# Header format: "Authorization: Bearer eyJhbGci..."
security = HTTPBearer()


# ── Pydantic models ──────────────────────────────────────
# Pydantic validates request/response data automatically
# If data doesn't match — FastAPI returns 422 error

class SignupRequest(BaseModel):
    """What we expect in the request body for signup."""
    email: str
    username: str
    password: str

    class Config:
        # Example shown in /docs
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "username": "john_doe",
                "password": "securepassword123"
            }
        }


class LoginRequest(BaseModel):
    """What we expect for login."""
    email: str
    password: str


class TokenResponse(BaseModel):
    """What we return after successful login/signup."""
    access_token: str
    token_type: str = "bearer"
    user_id: int
    email: str
    username: str


class UserResponse(BaseModel):
    """User info returned by /auth/me"""
    id: int
    email: str
    username: str
    is_active: bool


# ── Dependency: get current user ─────────────────────────
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    FastAPI dependency that extracts current user from JWT token.

    Used in any protected endpoint:
    current_user = Depends(get_current_user)

    Flow:
    1. Extract token from Authorization header
    2. Verify token signature and expiry
    3. Get user from database
    4. Return user or raise 401 error
    """
    token = credentials.credentials

    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user_id = int(payload["sub"])
    user = get_user_by_id(db, user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )

    return user


# ── Endpoints ────────────────────────────────────────────

@router.post("/signup", response_model=TokenResponse)
def signup(request: SignupRequest, db: Session = Depends(get_db)):
    """
    Register a new user.

    POST /auth/signup
    Body: {"email": "...", "username": "...", "password": "..."}

    Returns JWT token immediately after signup.
    User doesn't need to login separately.
    """

    # Check if email already exists
    existing = get_user_by_email(db, request.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Validate password length
    if len(request.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters"
        )

    # Create user
    user = create_user(
        db=db,
        email=request.email,
        username=request.username,
        password=request.password
    )

    # Generate token
    token = create_access_token(user.id, user.email)

    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        username=user.username
    )


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """
    Login with email and password.

    POST /auth/login
    Body: {"email": "...", "password": "..."}

    Returns JWT token on success.
    Raises 401 on wrong credentials.
    """

    user = authenticate_user(db, request.email, request.password)

    if not user:
        # Important: don't say "wrong password" or "email not found"
        # That gives attackers information about valid emails
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )

    token = create_access_token(user.id, user.email)

    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        username=user.username
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user=Depends(get_current_user)):
    """
    Get current user's profile.

    GET /auth/me
    Header: Authorization: Bearer <token>

    Returns user info if token is valid.
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        username=current_user.username,
        is_active=current_user.is_active
    )