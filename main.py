from fastapi import FastAPI, HTTPException, status, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta
from typing import List
from sqlalchemy.orm import Session

# Import our custom schemas and database helper configuration
from models import LocationCoords, RestaurantDiscoveryCard, UserSignUp, UserLogin, TokenResponse, DBUser, DBFavorite
from google_engine import fetch_places_from_google, compute_and_rank_forks, get_ai_mood_keyword
from database import engine, Base, get_db

# Automatically create the physical sqlite table schema on server launch
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Fork Finder Premium Stack API",
    description="Production-ready backend engine featuring SQLite database persistence, password encryption, CORS enablement, and geolocated AI mood calculations.",
    version="3.0.0"
)

# Configure Cross-Origin Resource Sharing (CORS) to permit front-end web connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all client browser origins during local development phases
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Passlib configuration targeting the secure bcrypt hashing engine
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT configuration settings for user authentication tracking
JWT_SECRET = "SUPER_SECRET_FORK_FINDER_KEY_DO_NOT_SHARE"
ALGORITHM = "HS256"


# =====================================================================
# AUTHENTICATION MODULES
# =====================================================================

@app.post("/api/v1/auth/signup", status_code=status.HTTP_201_CREATED)
def signup(user: UserSignUp, db: Session = Depends(get_db)):
    """
    Registers a brand new user profile, runs their password through an irreversible
    bcrypt hash algorithm, and writes them permanently into the SQLite storage layer.
    """
    # Query the physical database to check if the incoming email is already taken
    db_user = db.query(DBUser).filter(DBUser.email == user.email).first()
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Email is already registered in database."
        )
    
    # Hash the password safely using passlib
    hashed_pass = pwd_context.hash(user.password)
    
    # Instantiate the SQLAlchemy table model and insert it into disk memory
    new_user = DBUser(email=user.email, name=user.name, hashed_password=hashed_pass)
    db.add(new_user)
    db.commit()
    
    return {"status": "Success", "message": f"Account permanently created for {user.name}."}


@app.post("/api/v1/auth/login", response_model=TokenResponse)
def login(user: UserLogin, db: Session = Depends(get_db)):
    """
    Verifies user credentials against the database and returns a digitally-signed 
    JWT access token string acting as an authenticated session token.
    ```
    """
    # Fetch the user profile by email
    db_user = db.query(DBUser).filter(DBUser.email == user.email).first()
    
    # Verify both the user's existence and compare the hashed credentials safely
    if not db_user or not pwd_context.verify(user.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid email login credentials provided."
        )
        
    # Generate a secure JWT boarding pass token expiring in 24 hours
    expire = datetime.utcnow() + timedelta(hours=24)
    token_data = {"sub": user.email, "exp": expire}
    encoded_jwt = jwt.encode(token_data, JWT_SECRET, algorithm=ALGORITHM)
    
    return {"access_token": encoded_jwt, "token_type": "bearer"}


# =====================================================================
# DISCOVERY MODULES
# =====================================================================

@app.post("/api/v1/discover", response_model=List[RestaurantDiscoveryCard])
def discover_restaurants(coords: LocationCoords, filter_type: str = Query("All", description="Filter conditions like 'All' or 'Open Now'")):
    """
    Queries location data, maps the proximity circle parameters, and returns
    a sorted, ranked breakdown list of nearby dining points.
    """
    try:
        raw_data = fetch_places_from_google(coords.latitude, coords.longitude)
        processed = compute_and_rank_forks(coords.latitude, coords.longitude, raw_data)
        
        if filter_type == "Open Now":
            processed = [r for r in processed if r["open_now"] is True]
            
        return processed
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@app.post("/api/v1/discover/ai-mood", response_model=List[RestaurantDiscoveryCard])
def discover_by_mood(coords: LocationCoords, mood: str = Query(..., description="The abstract vibe/mood selection string (e.g., 'cozy', 'celebration')")):
    """
    Passes an abstract vibe matrix key through an AI keyword routing matrix,
    pulling specialized, proximity-sorted points of interest.
    """
    keyword = get_ai_mood_keyword(mood)
    if not keyword:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mood profile not recognized.")
        
    raw_data = fetch_places_from_google(coords.latitude, coords.longitude, keyword=keyword)
    processed = compute_and_rank_forks(coords.latitude, coords.longitude, raw_data)
    
    return processed


# =====================================================================
# USER PROFILE COLLECTIONS MODULE
# =====================================================================

@app.post("/api/v1/favorites/save")
def save_favorite_restaurant(user_email: str = Query(...), restaurant_id: str = Query(...), restaurant_name: str = Query(...), db: Session = Depends(get_db)):
    """
    Logs a saved restaurant card into the user's permanent account storage matrix.
    """
    # Verify user profile exists
    user_check = db.query(DBUser).filter(DBUser.email == user_email).first()
    if not user_check:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account record profile not found.")
        
    # Prevent duplicate entries in personal lists
    duplicate = db.query(DBFavorite).filter(DBFavorite.user_email == user_email, DBFavorite.restaurant_id == restaurant_id).first()
    if duplicate:
        return {"status": "Success", "message": "Restaurant already registered in favorites list."}
        
    new_fav = DBFavorite(user_email=user_email, restaurant_id=restaurant_id, restaurant_name=restaurant_name)
    db.add(new_fav)
    db.commit()
    
    return {"status": "Success", "message": f"Successfully added {restaurant_name} to profile collections!"}