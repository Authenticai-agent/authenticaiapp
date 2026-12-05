"""
Authentication utilities
"""
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from datetime import datetime, timedelta
import os
from typing import Optional
from database import get_admin_db
from utils.logger import setup_logger

# Import schemas from models
from models.schemas import TokenData, User

logger = setup_logger()

SECRET_KEY = os.getenv("JWT_SECRET")
# Only HMAC algorithms are valid for a shared secret; never accept "none".
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
if ALGORITHM not in ("HS256", "HS384", "HS512"):
    raise RuntimeError(f"Unsupported JWT_ALGORITHM: {ALGORITHM}")
if not SECRET_KEY:
    logger.error("JWT_SECRET is not set; all authenticated requests will be rejected")

security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current authenticated user"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not SECRET_KEY:
        raise credentials_exception
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception

    db = get_admin_db()  # Use admin client to bypass RLS for user lookup
    try:
        result = db.table("users").select("*").eq("email", token_data.email).execute()
        if not result.data:
            raise credentials_exception
        user_data = result.data[0]

        # Import the mapping function
        from routers.users import map_db_to_user_format
        mapped_user_data = map_db_to_user_format(user_data)

        return User(**mapped_user_data)
    except Exception as e:
        logger.error("Error fetching user data: %s", e)
        raise credentials_exception


async def require_user_scope(request: Request, current_user: User = Depends(get_current_user)) -> User:
    """Require a logged-in user and block access to other users' data.

    Any ``user_id`` given in the path, the query string or a top-level JSON
    body field must match the authenticated user. Routes that use the service
    role client (which bypasses RLS) depend on this for isolation.
    """
    candidates = [request.path_params.get("user_id"), request.query_params.get("user_id")]
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and \
            request.headers.get("content-type", "").startswith("application/json"):
        try:
            body = await request.json()
        except Exception:
            body = None
        if isinstance(body, dict):
            candidates.append(body.get("user_id"))

    for user_id in candidates:
        if user_id is not None and str(user_id) != str(current_user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return current_user
