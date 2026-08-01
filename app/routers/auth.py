import datetime
import uuid
import jwt
from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy.orm import Session
import bcrypt
from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/api/auth", tags=["auth"])

SESSION_COOKIE_NAME = "session_id"
SESSION_EXPIRY_DAYS = 30

JWT_SECRET = "jwt_access_secret_smart_cart_key_2026"
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_COOKIE_NAME = "access_token"
REFRESH_TOKEN_COOKIE_NAME = "refresh_token"

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False

# Dependency to check or issue session ID (including guest)
def get_or_create_session_id(request: Request, response: Response, db: Session = Depends(get_db)) -> str:
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    
    # Check if we have a logged-in user via JWT
    current_user_id = None
    access_token = request.cookies.get(ACCESS_TOKEN_COOKIE_NAME)
    if access_token:
        try:
            payload = jwt.decode(access_token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            current_user_id = payload.get("user_id")
        except Exception:
            pass

    if session_token:
        # Verify if session exists and is not expired
        db_session = db.query(models.Session).filter(models.Session.session_token == session_token).first()
        if db_session and db_session.expires_at > datetime.datetime.utcnow():
            if current_user_id and db_session.user_id != current_user_id:
                db_session.user_id = current_user_id
                db.commit()
            return session_token

    # Generate new session
    new_token = str(uuid.uuid4())
    expiry = datetime.datetime.utcnow() + datetime.timedelta(days=SESSION_EXPIRY_DAYS)
    
    db_session = models.Session(
        session_token=new_token,
        user_id=current_user_id,
        expires_at=expiry
    )
    db.add(db_session)
    db.commit()
    
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=new_token,
        httponly=True,
        max_age=SESSION_EXPIRY_DAYS * 24 * 60 * 60,
        expires=expiry.strftime("%a, %d-%b-%Y %H:%M:%S GMT"),
        samesite="lax"
    )
    return new_token

# Dependency to get current user based on JWT session
def get_current_user(request: Request, response: Response, db: Session = Depends(get_db)):
    access_token = request.cookies.get(ACCESS_TOKEN_COOKIE_NAME)
    user_id = None
    
    if access_token:
        try:
            payload = jwt.decode(access_token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            user_id = payload.get("user_id")
        except jwt.ExpiredSignatureError:
            pass
        except jwt.InvalidTokenError:
            pass
            
    if not user_id:
        # Try refresh token
        refresh_token = request.cookies.get(REFRESH_TOKEN_COOKIE_NAME)
        if refresh_token:
            db_ref = db.query(models.RefreshToken).filter(
                models.RefreshToken.token_hash == refresh_token,
                models.RefreshToken.revoked == False
            ).first()
            if db_ref and db_ref.expires_at > datetime.datetime.utcnow():
                user_id = db_ref.user_id
                # Issue new access token
                new_access = jwt.encode(
                    {
                        "user_id": user_id,
                        "role": db_ref.user.role,
                        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=15)
                    },
                    JWT_SECRET,
                    algorithm=JWT_ALGORITHM
                )
                response.set_cookie(
                    key=ACCESS_TOKEN_COOKIE_NAME,
                    value=new_access,
                    httponly=True,
                    max_age=15 * 60,
                    samesite="lax"
                )
                
    if user_id:
        return db.query(models.User).filter(models.User.id == user_id).first()
    return None

# Dependency to enforce role checks
def require_roles(allowed_roles: list[str]):
    def dependency(user: models.User = Depends(get_current_user)):
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated. Please log in."
            )
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(allowed_roles)}"
            )
        return user
    return dependency

@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: schemas.UserRegister, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered.")
        
    new_user = models.User(
        name=user_data.name,
        email=user_data.email,
        phone=user_data.phone,
        password_hash=hash_password(user_data.password),
        role="customer" # default registered role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.post("/login")
def login(login_data: schemas.UserLogin, response: Response, request: Request, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == login_data.email).first()
    if not user or not verify_password(login_data.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Invalid email or password.")
        
    # Generate JWT access token
    access_token = jwt.encode(
        {
            "user_id": user.id,
            "role": user.role,
            "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=15)
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )
    
    # Generate Refresh Token
    refresh_token_val = str(uuid.uuid4())
    refresh_expiry = datetime.datetime.utcnow() + datetime.timedelta(days=30)
    db_refresh = models.RefreshToken(
        user_id=user.id,
        token_hash=refresh_token_val,
        expires_at=refresh_expiry
    )
    db.add(db_refresh)
    
    # Associate user with current session or create a new one for cart compatibility
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    expiry = datetime.datetime.utcnow() + datetime.timedelta(days=SESSION_EXPIRY_DAYS)
    
    db_session = None
    if session_token:
        db_session = db.query(models.Session).filter(models.Session.session_token == session_token).first()
        
    if db_session and db_session.expires_at > datetime.datetime.utcnow():
        # Update existing session
        db_session.user_id = user.id
        db_session.expires_at = expiry
    else:
        # Create new session
        session_token = str(uuid.uuid4())
        db_session = models.Session(
            session_token=session_token,
            user_id=user.id,
            expires_at=expiry
        )
        db.add(db_session)
        
    db.commit()
    
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE_NAME,
        value=access_token,
        httponly=True,
        max_age=15 * 60,
        samesite="lax"
    )
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token_val,
        httponly=True,
        max_age=30 * 24 * 60 * 60,
        expires=refresh_expiry.strftime("%a, %d-%b-%Y %H:%M:%S GMT"),
        samesite="lax"
    )
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        httponly=True,
        max_age=SESSION_EXPIRY_DAYS * 24 * 60 * 60,
        expires=expiry.strftime("%a, %d-%b-%Y %H:%M:%S GMT"),
        samesite="lax"
    )
    return {"role": user.role, "name": user.name, "email": user.email}

@router.post("/logout")
def logout(response: Response, request: Request, db: Session = Depends(get_db)):
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    if session_token:
        db.query(models.Session).filter(models.Session.session_token == session_token).delete()
    
    refresh_token = request.cookies.get(REFRESH_TOKEN_COOKIE_NAME)
    if refresh_token:
        db.query(models.RefreshToken).filter(models.RefreshToken.token_hash == refresh_token).update({models.RefreshToken.revoked: True})
        
    db.commit()
    
    response.delete_cookie(SESSION_COOKIE_NAME)
    response.delete_cookie(ACCESS_TOKEN_COOKIE_NAME)
    response.delete_cookie(REFRESH_TOKEN_COOKIE_NAME)
    return {"message": "Logged out successfully"}

@router.get("/me")
def me(request: Request, user: models.User = Depends(get_current_user)):
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not user:
        return {"role": "guest", "session_id": session_token}
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "phone": user.phone,
        "session_id": session_token
    }
