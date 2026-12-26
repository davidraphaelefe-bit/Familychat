from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.security import (
    clear_auth_cookie,
    create_access_token,
    hash_password,
    set_auth_cookie,
    verify_password,
)
from app.db.models import UserRecord
from app.db.storage import (
    create_user,
    get_user_by_email,
    get_user_by_identifier,
    get_user_by_username,
    update_password,
)
from app.deps import get_current_user
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    SignupRequest,
    UserPublic,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def to_public_user(user: UserRecord) -> UserPublic:
    return UserPublic(
        id=user.id,
        email=user.email,
        username=user.username,
        phone=user.phone,
        country=user.country,
        created_at=user.created_at,
    )


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest, response: Response) -> AuthResponse:
    existing_email = await get_user_by_email(payload.email)
    if existing_email:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    existing_username = await get_user_by_username(payload.username)
    if existing_username:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken")

    user = await create_user(
        email=payload.email,
        username=payload.username,
        phone=payload.phone,
        country=payload.country,
        password_hash=hash_password(payload.password),
    )

    token = create_access_token({"sub": str(user.id)})
    set_auth_cookie(response, token)
    return AuthResponse(user=to_public_user(user), message="Account created successfully")


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, response: Response) -> AuthResponse:
    user = await get_user_by_identifier(payload.identifier)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token({"sub": str(user.id)})
    set_auth_cookie(response, token)
    return AuthResponse(user=to_public_user(user), message="Logged in successfully")


@router.post("/logout", response_model=MessageResponse)
async def logout(response: Response) -> MessageResponse:
    clear_auth_cookie(response)
    return MessageResponse(message="Logged out")


@router.get("/me", response_model=AuthResponse)
async def me(current_user: UserRecord = Depends(get_current_user)) -> AuthResponse:
    return AuthResponse(user=to_public_user(current_user), message="Authenticated")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(payload: ForgotPasswordRequest) -> MessageResponse:
    # Simple reset flow for demo: verify account exists by email, then update password hash.
    # For production, use a time-limited emailed reset token instead of direct reset.
    user = await get_user_by_email(payload.email)
    if not user:
        # Avoid leaking which emails exist.
        return MessageResponse(message="If that email exists, the password has been reset")

    await update_password(user.id, hash_password(payload.new_password))
    return MessageResponse(message="If that email exists, the password has been reset")


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: UserRecord = Depends(get_current_user),
) -> MessageResponse:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must be different")

    await update_password(current_user.id, hash_password(payload.new_password))
    return MessageResponse(message="Password updated successfully")
