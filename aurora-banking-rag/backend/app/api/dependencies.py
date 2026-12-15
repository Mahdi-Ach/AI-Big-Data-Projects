
# ruff: noqa: B008
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Return the authenticated user."""

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = (
        credentials.credentials
        if credentials is not None
        else request.cookies.get("access_token")
    )

    if token is None:
        raise unauthorized

    try:
        user_id = decode_access_token(token)
    except jwt.InvalidTokenError:
        raise unauthorized from None

    user = db.scalar(select(User).where(User.id == user_id))

    if user is None:
        raise unauthorized

    return user

def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Return the authenticated admin user."""

    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required",
        )

    return current_user
