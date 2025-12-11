from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from db import get_db
from models import User, Twit
from apps.auth.auths import get_current_user
from apps.twits.schemas import TwitCreate, TwitResponse, TwitUpdate


twit_routers = APIRouter(
    prefix="/api/twits",
    tags=["Twits"]
)


@twit_routers.post("/", response_model=TwitResponse, status_code=status.HTTP_201_CREATED)
async def create_twit(
    twit_in: TwitCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new twit (requires JWT authentication)"""
    twit = Twit(
        title=twit_in.title,
        description=twit_in.description,
        user_id=current_user.id
    )
    db.add(twit)
    await db.commit()
    await db.refresh(twit)
    
    # Create response with author name
    response_data = {
        "id": twit.id,
        "title": twit.title,
        "description": twit.description,
        "user_id": twit.user_id,
        "author_name": current_user.first_name
    }
    
    return TwitResponse(**response_data)


@twit_routers.get("/", response_model=List[TwitResponse])
async def get_all_twits(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """Get all twits"""
    result = await db.execute(
        select(Twit, User)
        .join(User, Twit.user_id == User.id)
        .offset(skip)
        .limit(limit)
    )
    twits_with_users = result.all()
    
    twit_responses = []
    for twit, user in twits_with_users:
        twit_responses.append(
            TwitResponse(
                id=twit.id,
                title=twit.title,
                description=twit.description,
                user_id=twit.user_id,
                author_name=user.first_name
            )
        )
    
    return twit_responses


@twit_routers.get("/{twit_id}", response_model=TwitResponse)
async def get_twit(twit_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific twit by ID"""
    result = await db.execute(
        select(Twit, User)
        .join(User, Twit.user_id == User.id)
        .where(Twit.id == twit_id)
    )
    twit_with_user = result.first()
    
    if not twit_with_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Twit not found"
        )
    
    twit, user = twit_with_user
    
    return TwitResponse(
        id=twit.id,
        title=twit.title,
        description=twit.description,
        user_id=twit.user_id,
        author_name=user.first_name
    )


@twit_routers.put("/{twit_id}", response_model=TwitResponse)
async def update_twit(
    twit_id: int,
    twit_update: TwitUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a twit (requires JWT authentication and ownership)"""
    result = await db.execute(select(Twit).where(Twit.id == twit_id))
    twit = result.scalar_one_or_none()
    
    if not twit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Twit not found"
        )
    
    # Check if current user is the author
    if twit.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this twit"
        )
    
    # Update fields if provided
    if twit_update.title is not None:
        twit.title = twit_update.title
    if twit_update.description is not None:
        twit.description = twit_update.description
    
    await db.commit()
    await db.refresh(twit)
    
    return TwitResponse(
        id=twit.id,
        title=twit.title,
        description=twit.description,
        user_id=twit.user_id,
        author_name=current_user.first_name
    )


@twit_routers.delete("/{twit_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_twit(
    twit_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a twit (requires JWT authentication and ownership)"""
    result = await db.execute(select(Twit).where(Twit.id == twit_id))
    twit = result.scalar_one_or_none()
    
    if not twit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Twit not found"
        )
    
    # Check if current user is the author
    if twit.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this twit"
        )
    
    await db.delete(twit)
    await db.commit()


@twit_routers.get("/my/twits", response_model=List[TwitResponse])
async def get_my_twits(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all twits by the current authenticated user"""
    result = await db.execute(
        select(Twit).where(Twit.user_id == current_user.id)
    )
    twits = result.scalars().all()
    
    return [
        TwitResponse(
            id=twit.id,
            title=twit.title,
            description=twit.description,
            user_id=twit.user_id,
            author_name=current_user.first_name
        )
        for twit in twits
    ]
