
from fastapi import APIRouter, HTTPException, status

from app.security.schemas import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
)
from app.security.hashing import hash_password, verify_password
from app.security.jwt_handler import create_access_token
from app.database.user_repository import create_user, get_user_by_email


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(request: RegisterRequest):

    email = str(request.email).lower().strip()

    existing_user = get_user_by_email(email)

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Cette adresse email est déjà utilisée."
        )

    hashed_password = hash_password(request.password)

    user = create_user(
        email=email,
        password_hash=hashed_password
    )

    if user is None:
        raise HTTPException(
            status_code=500,
            detail="Impossible de créer le compte."
        )

    return user


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest):

    email = str(request.email).lower().strip()

    user = get_user_by_email(email)

    if user is None or not verify_password(
        request.password,
        user["password_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Email ou mot de passe incorrect."
        )

    if not user["is_active"]:
        raise HTTPException(
            status_code=403,
            detail="Ce compte est désactivé."
        )

    access_token = create_access_token(
        user_id=user["user_id"],
        role=user["role"]
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }
