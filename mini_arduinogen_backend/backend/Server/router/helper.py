from fastapi import HTTPException, status, Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.Server.core.models import SessionLocal, User 
from backend.Server.utils.jwt_handler import verify_token


security = HTTPBearer()

# ==========================
# Helper & Dependencies
# ==========================


#// Extract and validate current user_id from JWT access token.
#// Additionally: if JWT includes token_version ('tv'), compare with DB value (optional revoke).
def get_current_user(authorization: HTTPAuthorizationCredentials = Depends(security)) -> str:
    token = authorization.credentials
    payload = verify_token(token, "access")
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")

    # Optional: check token_version embedded in JWT vs DB
    token_tv = payload.get("tv", None)  # 'tv' = token_version (optional)
    if token_tv is not None:
        
        # fetch user token_version from DB and compare
        with SessionLocal() as db:
            user = db.query(User).filter(User.user_id == user_id).first()
            if not user:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
            
            # if DB has token_version attribute, enforce equality
            db_tv = getattr(user, "token_version", None)
            if db_tv is not None and int(token_tv) != int(db_tv):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revoked")

    return user_id


#// Normalize service responses into JSONResponse with proper status code.
def _service_response(result: dict):
    status_code = result.get("status_code", 200)
    
    # Ensure consistent envelope: if service already returns {"message":..., "data":...}, pass it through
    return JSONResponse(content=result, status_code=status_code)