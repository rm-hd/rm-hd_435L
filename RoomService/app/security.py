from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from .config import settings

import logging

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
logger = logging.getLogger(__name__)
def hash_password(password: str) -> str:
    """Hash password with bcrypt (max 72 bytes)"""
    logger.info(f"hash_password called")
    logger.info(f"Password type: {type(password)}")
    logger.info(f"Password length (chars): {len(password) if password else 'None'}")

    if password:
        password_bytes = password.encode('utf-8')
        logger.info(f"Password byte length: {len(password_bytes)}")

        # Bcrypt has a 72-byte limit, so truncate if necessary
        if len(password_bytes) > 72:
            logger.warning(f"Password exceeds 72 bytes ({len(password_bytes)}), truncating")
            # Truncate at character level, not byte level to avoid splitting UTF-8
            password = password[:72]

    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify plain password against hashed password"""
# Bcrypt has a 72-byte limit, so truncate if necessary
    if plain_password:
     password_bytes = plain_password.encode('utf-8')
     if len(password_bytes) > 72:
        plain_password = plain_password[:72]

    return pwd_context.verify(plain_password, hashed_password)




def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verify_token(token: str) -> Optional[dict]:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None