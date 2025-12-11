from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import timedelta
from jose import jwt, JWTError

from db import get_db
from models import User
from config import settings
from apps.auth.auths import (
    get_password_hash, 
    authenticate_user, 
    create_access_token, 
    get_current_user,
    get_user_by_email
)
from apps.auth.schemas import (
    SignupRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    MessageResponse
)

from email_utils import send_verification_code_email

auth_routers = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


@auth_routers.post("/signup", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def signup(user_in: SignupRequest, db: AsyncSession = Depends(get_db)):
    """Register a new user and send verification email"""
    existing_user = await get_user_by_email(db, user_in.email)

    if existing_user:
        if existing_user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        else:
            existing_user.hashed_password = get_password_hash(user_in.password)
            existing_user.first_name = user_in.first_name
            await db.commit()
            await db.refresh(existing_user)
            try:
                await send_verification_code_email(existing_user.email, db)
            except Exception as e:
                print(f"Failed to send verification email: {e}")
            
            return MessageResponse(message="User created successfully. Please check your email to verify your account.")
    
    # Create new user
    user = User(
        email=user_in.email,
        first_name=user_in.first_name,
        hashed_password=get_password_hash(user_in.password),
        is_verified=False
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # Send verification email
    try:
        await send_verification_code_email(user.email, db)
    except Exception as e:
        print(f"Failed to send verification email: {e}")
    
    return MessageResponse(message="User created successfully. Please check your email to verify your account.")


@auth_routers.post("/signin", response_model=TokenResponse)
async def login(user_in: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate user and return JWT token"""
    user = await authenticate_user(db, user_in.email, user_in.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email before logging in"
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(subject=user.email, expires_delta=access_token_expires)
    
    return TokenResponse(access_token=access_token)


@auth_routers.post("/verify-email", response_model=MessageResponse)
async def verify_email(verification: dict, db: AsyncSession = Depends(get_db)):
    """Verify user email with OTP code"""
    email = verification.get("email")
    code = verification.get("code")
    
    if not email or not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and code are required"
        )
    
    user = await get_user_by_email(db, email)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.is_verified:
        return MessageResponse(message="Email already verified")
    
    if user.otp != code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code"
        )
    
    # Verify the user
    user.is_verified = True
    user.otp = None
    await db.commit()
    
    return MessageResponse(message="Email verified successfully")


@auth_routers.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(request: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Send password reset OTP to user's email"""
    user = await get_user_by_email(db, request.email)
    
    if not user:
        # Don't reveal if user exists or not
        return MessageResponse(message="If the email exists, a reset code has been sent")
    
    # Generate and send OTP
    try:
        await send_verification_code_email(user.email, db)
    except Exception as e:
        print(f"Failed to send reset email: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send reset code"
        )
    
    return MessageResponse(message="Password reset code sent to your email")




@auth_routers.post("/verify-email-forget", response_model=TokenResponse)
async def verify_email(verification: dict, db: AsyncSession = Depends(get_db)):
    """Verify user email with OTP code"""
    email = verification.get("email")
    code = verification.get("code")
    
    if not email or not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and code are required"
        )
    
    user = await get_user_by_email(db, email)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    
    if user.otp != code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code"
        )
    
    # Verify the user
    user.is_verified = True
    user.otp = None
    await db.commit()
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(subject=user.email, expires_delta=access_token_expires)
    
    return TokenResponse(access_token=access_token)
   


@auth_routers.post("/reset-password", response_model=MessageResponse)
async def reset_password(request: dict, db: AsyncSession = Depends(get_db)):
    """Reset password using OTP code"""
    email = request.get("email")
    code = request.get("code")
    new_password = request.get("new_password")
    
    if not email or not code or not new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email, code, and new_password are required"
        )
    
    if len(new_password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters"
        )
    
    user = await get_user_by_email(db, email)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.otp != code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid reset code"
        )
    
    # Reset the password
    user.hashed_password = get_password_hash(new_password)
    user.otp = None
    await db.commit()
    
    return MessageResponse(message="Password reset successfully")


@auth_routers.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current authenticated user information"""
    return current_user
