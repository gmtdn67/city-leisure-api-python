from fastapi import APIRouter, Depends, HTTPException, status
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.permissions import require_role
from app.models.enums import Role
from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_refresh_token,
    verify_password,
    verify_refresh_token,
)
from app.models.user import User
from app.models.enums import Role
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    UserResponse,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


def create_auth_response(user: User) -> AuthResponse:
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    user.refreshTokenHash = hash_refresh_token(refresh_token)

    return AuthResponse(
        accessToken=access_token,
        refreshToken=refresh_token,
        user=user,
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).where(User.email == data.email)
    )

    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=409,
            detail="User with this email already exists",
        )

    user = User(
        email=data.email,
        passwdHash=hash_password(data.password),
        role=Role.ORGANIZER,
    )

    db.add(user)

    try:
        await db.flush()

        response = create_auth_response(user)

        await db.commit()
        await db.refresh(user)

        return response

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=409,
            detail="User with this email already exists",
        )


@router.post("/login", response_model=AuthResponse)
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).where(User.email == data.email)
    )

    user = result.scalar_one_or_none()

    if user is None or not verify_password(
        data.password,
        user.passwdHash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    response = create_auth_response(user)

    await db.commit()

    return response


@router.post("/refresh", response_model=AuthResponse)
async def refresh(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        payload = decode_token(data.refreshToken)

        if payload.get("type") != "refresh":
            raise ValueError("Invalid token type")

        user_id = int(payload["sub"])

    except (JWTError, ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token",
        )

    result = await db.execute(
        select(User).where(User.id == user_id)
    )

    user = result.scalar_one_or_none()

    if (
        user is None
        or user.refreshTokenHash is None
        or not verify_refresh_token(
            data.refreshToken,
            user.refreshTokenHash,
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token",
        )

    response = create_auth_response(user)

    await db.commit()

    return response


@router.post("/logout", response_model=MessageResponse)
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    current_user.refreshTokenHash = None

    await db.commit()

    return MessageResponse(
        message="Successfully logged out"
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user

@router.get("/organizer-only")
async def organizer_only(
    current_user: User = Depends(require_role(Role.ORGANIZER)),
):
    return {
        "message": "Organizer access granted",
        "user": current_user.email,
    }

@router.get("/moderator-only")
async def moderator_only(
    current_user: User = Depends(require_role(Role.MODERATOR)),
):
    return {
        "message": "Moderator access granted",
        "user": current_user.email,
    }