import datetime
import uuid
from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy.orm import Session
import bcrypt
from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/api/auth", tags=["auth"])

SESSION_COOKIE_NAME = "session_id"
SESSION_EXPIRY_DAYS = 30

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
    
    if session_token:
        # Verify if session exists and is not expired
        db_session = db.query(models.Session).filter(models.Session.session_token == session_token).first()
        if db_session and db_session.expires_at > datetime.datetime.utcnow():
            return session_token

    # Generate new guest session
    new_token = str(uuid.uuid4())
    expiry = datetime.datetime.utcnow() + datetime.timedelta(days=SESSION_EXPIRY_DAYS)
    
    db_session = models.Session(
        session_token=new_token,
        user_id=None, # Null means guest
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

# Dependency to get current user based on session
def get_current_user(request: Request, db: Session = Depends(get_db)):
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not session_token:
        return None
        
    db_session = db.query(models.Session).filter(models.Session.session_token == session_token).first()
    if not db_session or db_session.expires_at < datetime.datetime.utcnow():
        return None
        
    if db_session.user_id is None:
        return None # Guest session
        
    return db.query(models.User).filter(models.User.id == db_session.user_id).first()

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
        
    # Associate user with current session or create a new one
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
        db.commit()
    response.delete_cookie(SESSION_COOKIE_NAME)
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
