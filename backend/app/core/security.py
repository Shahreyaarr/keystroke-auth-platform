"""
Security Utilities - JWT, Password Hashing, Encryption
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from cryptography.fernet import Fernet
import base64
import hashlib
import secrets
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Encryption key (should be stored securely in production)
ENCRYPTION_KEY = base64.urlsafe_b64encode(
    settings.SECRET_KEY[:32].encode().ljust(32, b'0')
)
cipher_suite = Fernet(ENCRYPTION_KEY)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        logger.error(f"Password verification error: {e}")
        return False


def get_password_hash(password: str) -> str:
    """Generate password hash"""
    return pwd_context.hash(password)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "access"
    })
    
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def create_refresh_token(data: Dict[str, Any]) -> str:
    """Create JWT refresh token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "refresh"
    })
    
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and verify JWT token"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError as e:
        logger.warning(f"Token decode error: {e}")
        return None


def encrypt_data(data: str) -> str:
    """Encrypt sensitive data"""
    try:
        encrypted = cipher_suite.encrypt(data.encode())
        return base64.urlsafe_b64encode(encrypted).decode()
    except Exception as e:
        logger.error(f"Encryption error: {e}")
        raise


def decrypt_data(encrypted_data: str) -> str:
    """Decrypt sensitive data"""
    try:
        decoded = base64.urlsafe_b64decode(encrypted_data.encode())
        decrypted = cipher_suite.decrypt(decoded)
        return decrypted.decode()
    except Exception as e:
        logger.error(f"Decryption error: {e}")
        raise


def generate_secure_token(length: int = 32) -> str:
    """Generate cryptographically secure random token"""
    return secrets.token_urlsafe(length)


def generate_totp_secret() -> str:
    """Generate TOTP secret for MFA"""
    return base64.b32encode(secrets.token_bytes(20)).decode('utf-8')


def hash_sensitive_data(data: str) -> str:
    """One-way hash for sensitive data (PII)"""
    return hashlib.sha256(data.encode()).hexdigest()


def mask_email(email: str) -> str:
    """Mask email for display"""
    if '@' not in email:
        return email
    
    local, domain = email.split('@')
    if len(local) <= 2:
        masked_local = '*' * len(local)
    else:
        masked_local = local[0] + '*' * (len(local) - 2) + local[-1]
    
    return f"{masked_local}@{domain}"


def mask_phone(phone: str) -> str:
    """Mask phone number for display"""
    if len(phone) < 4:
        return '*' * len(phone)
    return '*' * (len(phone) - 4) + phone[-4:]


def generate_api_key() -> str:
    """Generate API key"""
    return f"ks_{secrets.token_urlsafe(32)}"


def generate_webhook_secret() -> str:
    """Generate webhook signing secret"""
    return f"whsec_{secrets.token_urlsafe(32)}"


def verify_webhook_signature(payload: str, signature: str, secret: str) -> bool:
    """Verify webhook signature using HMAC"""
    import hmac
    
    expected_signature = hmac.new(
        secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(signature, expected_signature)


def generate_backup_codes(count: int = 8) -> list:
    """Generate MFA backup codes"""
    codes = []
    for _ in range(count):
        code = ''.join(secrets.choice('0123456789ABCDEFGHJKMNPQRSTUVWXYZ') for _ in range(8))
        codes.append(code)
    return codes


def sanitize_input(text: str) -> str:
    """Sanitize user input to prevent XSS"""
    import html
    return html.escape(text.strip())


def validate_password_strength(password: str) -> Dict[str, Any]:
    """Validate password strength"""
    result = {
        "is_valid": True,
        "score": 0,
        "errors": []
    }
    
    # Length check
    if len(password) < 8:
        result["errors"].append("Password must be at least 8 characters long")
        result["is_valid"] = False
    else:
        result["score"] += 1
    
    # Uppercase check
    if not any(c.isupper() for c in password):
        result["errors"].append("Password must contain at least one uppercase letter")
        result["is_valid"] = False
    else:
        result["score"] += 1
    
    # Lowercase check
    if not any(c.islower() for c in password):
        result["errors"].append("Password must contain at least one lowercase letter")
        result["is_valid"] = False
    else:
        result["score"] += 1
    
    # Digit check
    if not any(c.isdigit() for c in password):
        result["errors"].append("Password must contain at least one digit")
        result["is_valid"] = False
    else:
        result["score"] += 1
    
    # Special character check
    if not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in password):
        result["errors"].append("Password must contain at least one special character")
        result["is_valid"] = False
    else:
        result["score"] += 1
    
    return result
