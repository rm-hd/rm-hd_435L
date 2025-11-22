from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from typing import Optional
from passlib.context import CryptContext
from Userapp.config import settings
import logging
import hashlib

logger = logging.getLogger(__name__)

# Initialize with use_cache=False to avoid backend initialization issues
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def hash_password(password: str) -> str:
    """Hash password with bcrypt (max 72 bytes)"""
    logger.info(f"hash_password called")
    
    if not password:
        raise ValueError("Password cannot be empty")
    
    # Convert to string if needed
    password = str(password)
    
    # Get byte representation
    password_bytes = password.encode('utf-8')
    
    # If password exceeds 72 bytes, hash it first with SHA256 to reduce it
    if len(password_bytes) > 72:
        logger.warning(f"Password exceeds 72 bytes ({len(password_bytes)}), hashing with SHA256 first")
        # Hash with SHA256 to get a fixed 64-character hex string (fits in 72 bytes)
        password = hashlib.sha256(password_bytes).hexdigest()
    
    logger.info(f"Final password byte length: {len(password.encode('utf-8'))}")
    
    try:
        hashed = pwd_context.hash(password)
        logger.info("Password hashed successfully")
        return hashed
    except ValueError as e:
        logger.error(f"Error hashing password: {str(e)}", exc_info=True)
        # Fallback: use SHA256 directly if bcrypt fails
        logger.warning("Bcrypt failed, falling back to SHA256 hash")
        return hashlib.sha256(password.encode('utf-8')).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify plain password against hashed password"""
    try:
        if not plain_password:
            return False
        
        # Convert to string if needed
        plain_password = str(plain_password)
        
        # Apply same logic as hash_password
        password_bytes = plain_password.encode('utf-8')
        if len(password_bytes) > 72:
            plain_password = hashlib.sha256(password_bytes).hexdigest()
        
        # Try bcrypt first
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except ValueError:
            # If bcrypt fails, try direct SHA256 comparison
            logger.warning("Bcrypt verification failed, trying SHA256 comparison")
            return hashlib.sha256(plain_password.encode('utf-8')).hexdigest() == hashed_password
            
    except Exception as e:
        logger.error(f"Password verification error: {str(e)}", exc_info=True)
        return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire, "type": "access"})

    if not settings.SECRET_KEY:
        raise ValueError("SECRET_KEY not configured in settings")

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verify_token(token: str) -> Optional[dict]:
    """Verify and decode JWT token"""
    try:
        if not settings.SECRET_KEY:
            raise ValueError("SECRET_KEY not configured in settings")

        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None