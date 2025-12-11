from pydantic import BaseModel, Field
from typing import Optional


class TwitCreate(BaseModel):
    """Schema for creating a new twit"""
    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field(..., min_length=1, max_length=3000)


class TwitResponse(BaseModel):
    """Schema for twit response"""
    id: int
    title: str
    description: str
    user_id: int
    author_name: str
    
    class Config:
        from_attributes = True


class TwitUpdate(BaseModel):
    """Schema for updating a twit"""
    title: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, min_length=1, max_length=3000)
