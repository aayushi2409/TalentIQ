from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_admin
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models import User
from app.models.enums import UserRole
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.services import activity_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(409, "An account with this email already exists")
    # The very first account becomes the admin; everyone after is a recruiter.
    role = UserRole.admin if db.query(User).count() == 0 else UserRole.recruiter
    user = User(email=email, password_hash=hash_password(body.password), full_name=body.full_name.strip(), role=role)
    db.add(user)
    db.flush()
    activity_service.log(db, user.id, "user.registered", "user", user.id)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id, user.role.value), user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower()).first()
    # Same message for unknown email and wrong password, so accounts cannot be enumerated.
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    activity_service.log(db, user.id, "user.login", "user", user.id)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id, user.role.value), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.get("/users", response_model=list[UserOut])
def list_users(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Admin only: manage accounts. Admins cannot read other recruiters' candidate data."""
    return db.query(User).order_by(User.id).all()


@router.patch("/users/{user_id}/active", response_model=UserOut)
def set_active(user_id: int, active: bool, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(404, "User not found")
    if target.id == admin.id:
        raise HTTPException(400, "You cannot deactivate your own account")
    target.is_active = active
    activity_service.log(db, admin.id, "user.activated" if active else "user.deactivated", "user", target.id)
    db.commit()
    return target
