from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.models import User, UserProfile
from app.schemas.schemas import (
    AuthMeResponse,
    PasswordUpdateRequest,
    TokenResponse,
    UserLogin,
    UserProfileOut,
    UserProfileUpdate,
    UserRegister,
)
from app.services.activity_service import log_activity

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    if payload.password != payload.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match.",
        )

    existing = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        hashed_password=hash_password(payload.password),
        college_name=payload.college_name.strip() if payload.college_name else None,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(user_id=user.id, preferred_theme="dark")
    db.add(profile)
    log_activity(db, user.id, "account_created", "Registered Career Nexus AI account")
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id)
    return TokenResponse(access_token=token, user=user)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    token = create_access_token(subject=user.id)
    return TokenResponse(access_token=token, user=user)


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    """Stateless JWT logout confirmation endpoint."""
    return {"message": "Logged out successfully."}


@router.patch("/password")
def update_password(
    payload: PasswordUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.new_password != payload.confirm_new_password:
        raise HTTPException(status_code=400, detail="New passwords do not match.")
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    current_user.hashed_password = hash_password(payload.new_password)
    log_activity(db, current_user.id, "password_updated", "Updated account password")
    db.commit()
    return {"message": "Password updated successfully."}


@router.get("/me", response_model=AuthMeResponse)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id, preferred_theme="dark")
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return AuthMeResponse(user=current_user, profile=UserProfileOut.model_validate(profile))


@router.patch("/profile", response_model=AuthMeResponse)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.college_name is not None:
        current_user.college_name = payload.college_name.strip() or None
    if payload.headline is not None:
        profile.headline = payload.headline
    if payload.bio is not None:
        profile.bio = payload.bio
    if payload.target_career_id is not None:
        profile.target_career_id = payload.target_career_id
    if payload.career_interests is not None:
        profile.career_interests = payload.career_interests
    if payload.graduation_year is not None:
        profile.graduation_year = payload.graduation_year
    if payload.branch is not None:
        profile.branch = payload.branch
    if payload.preferred_theme is not None and payload.preferred_theme in ("light", "dark"):
        profile.preferred_theme = payload.preferred_theme

    log_activity(db, current_user.id, "profile_updated", "Updated profile & career preferences")
    db.commit()
    db.refresh(current_user)
    db.refresh(profile)
    return AuthMeResponse(user=current_user, profile=UserProfileOut.model_validate(profile))
