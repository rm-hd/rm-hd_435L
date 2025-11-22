from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from Userapp.security import verify_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_user_id_role(
        token: str = Depends(oauth2_scheme),  # ← Token extracted here
      
) -> dict[str, str]:
   
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(401, "Invalid token")

    userid = payload.get("sub")
    role= payload.get("role")
    return {
        "user_id": userid,
        "role": role 
    }