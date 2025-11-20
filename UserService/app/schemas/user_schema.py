import re
from typing import List

from pydantic import EmailStr, BaseModel, Field, field_validator


def validate_username_format(v: str) -> str:
    """Shared username validator"""
    if not re.match(r'^[a-zA-Z0-9_]+$', v):
        raise ValueError('Username must contain only letters, numbers, and underscores')
    return v


def validate_password_strength(v: str) -> str:
    """Shared password validator"""
    if len(v) < 8:
        raise ValueError('Password must be at least 8 characters')
    if not re.search(r'[A-Z]', v):
        raise ValueError('Password must contain at least one uppercase letter')
    if not re.search(r'[a-z]', v):
        raise ValueError('Password must contain at least one lowercase letter')
    if not re.search(r'\d', v):
        raise ValueError('Password must contain at least one digit')
    return v

class UserRegisterRequest(BaseModel):
    full_name: str=Field(..., min_length=3, max_length=40)
    username: str=  Field(..., min_length=3, max_length=40  )
    email: EmailStr
    password: str=  Field(..., min_length=8)
    
    
    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        validate_username_format(v)

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
       validate_password_strength(v)

class UserLoginRequest(BaseModel):
    
    username: str=  Field(..., min_length=3, max_length=40  )
    password: str=  Field(..., min_length=8)

    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
       validate_username_format(v)
    @field_validator('password')
    @classmethod    
    def validate_password(cls, v):
       validate_password_strength(v)
    


class UserUpdateRequest(UserRegisterRequest):
   
    is_active:bool
    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
       validate_username_format(v)
    @field_validator('password')
    @classmethod    
    def validate_password(cls, v):
       validate_password_strength(v)

class UserResponse(BaseModel):
   
    username: str
    email: EmailStr
    role: str

class UserLoginResponse(UserResponse):
    token: str

class UserResponseList(BaseModel):    
   users: List[UserResponse]
   
  