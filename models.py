from pydantic import BaseModel, EmailStr
from typing import List, Optional
from database import Base
from sqlalchemy import Column, String, Integer, ForeignKey

# =====================================================================
# PHASE 1: PYDANTIC DATA STRUCTS (For API Request & Response Validation)
# =====================================================================

class LocationCoords(BaseModel):
    """Validates global GPS positioning metrics passed to the engine."""
    latitude: float
    longitude: float

class RestaurantDiscoveryCard(BaseModel):
    """Structures incoming parsed restaurant nodes for clean front-end UI parsing."""
    id: str
    name: str
    rating: Optional[float] = None
    user_ratings_total: Optional[int] = None
    address: str
    distance_miles: float
    cuisine_tags: List[str]
    price_level: Optional[int] = None
    open_now: Optional[bool] = None
    hero_image_url: Optional[str] = None

class UserSignUp(BaseModel):
    """Enforces strict validation rules for creating new client entries."""
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    """Enforces format compliance for processing authentication verification requests."""
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    """Guarantees the standardized return packet layout for signed session authorization codes."""
    access_token: str
    token_type: str


# =====================================================================
# PHASE 2: SQLALCHEMY PERSISTENCE MODELS (For Hard Drive Storage Setup)
# =====================================================================

class DBUser(Base):
    """Defines the user structural map within your local SQLite database engine."""
    __tablename__ = "users"
    
    email = Column(String, primary_key=True, index=True)
    name = Column(String)
    hashed_password = Column(String)

class DBFavorite(Base):
    """Links user profiles directly to their favorite restaurant ID flags."""
    __tablename__ = "favorites"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_email = Column(String, ForeignKey("users.email"), index=True)
    restaurant_id = Column(String, nullable=False)
    restaurant_name = Column(String, nullable=False)