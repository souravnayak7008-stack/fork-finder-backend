import requests
from geopy.distance import geodesic
from typing import List, Dict, Optional

# Paste your real Google Maps key here when ready. Leaving it empty uses premium fallbacks.
GOOGLE_API_KEY = "YOUR_GOOGLE_MAPS_API_KEY"

# Premium fallback data matrix for testing without a live Google billing key
LIVE_FALLBACK_DATA = [
    {"place_id": "fork_01", "name": "The Truffle Atelier", "rating": 4.9, "user_ratings_total": 420, "lat": 37.7752, "lng": -122.4199, "vicinity": "Civic Center, SF", "open_now": True, "types": ["fine dining", "cafe"], "price_level": 3},
    {"place_id": "fork_02", "name": "Neon Slice Pizza", "rating": 4.2, "user_ratings_total": 115, "lat": 37.7833, "lng": -122.4167, "vicinity": "Tenderloin, SF", "open_now": False, "types": ["pizza", "fast food"], "price_level": 1},
    {"place_id": "fork_03", "name": "Sakura Zen Sushi", "rating": 4.7, "user_ratings_total": 290, "lat": 37.7699, "lng": -122.4468, "vicinity": "The Haight, SF", "open_now": True, "types": ["sushi", "japanese"], "price_level": 4}
]

def fetch_places_from_google(lat: float, lng: float, keyword: str = "") -> List[Dict]:
    """Hits the real Google Places NearbySearch API directly or drops back to local data."""
    if GOOGLE_API_KEY == "YOUR_GOOGLE_MAPS_API_KEY":
        return LIVE_FALLBACK_DATA
        
    url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    params = {
        "location": f"{lat},{lng}",
        "radius": 5000,
        "type": "restaurant",
        "keyword": keyword,
        "key": GOOGLE_API_KEY
    }
    try:
        response = requests.get(url, params=params)
        return response.json().get("results", []) if response.status_code == 200 else LIVE_FALLBACK_DATA
    except Exception:
        return LIVE_FALLBACK_DATA

def compute_and_rank_forks(user_lat: float, user_lng: float, raw_places: List[Dict]) -> List[Dict]:
    """Calculates premium ellipsoidal line distances and maps structured response values."""
    results = []
    user_coords = (user_lat, user_lng)
    
    for place in raw_places:
        # Normalize real API data structure vs our fallback array structure
        geom = place.get("geometry", {}).get("location", {})
        p_lat = geom.get("lat", place.get("lat"))
        p_lng = geom.get("lng", place.get("lng"))
        
        # Fallback to user location if coordinates are entirely missing to prevent geo calculations from crashing
        if p_lat is None or p_lng is None:
            distance_mi = 0.0
        else:
            distance_mi = geodesic(user_coords, (p_lat, p_lng)).miles
        
        # Build image path resolution properties cleanly
        photo_ref = place.get("photos", [{}])[0].get("photo_reference", "")
        img_url = f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=800&photoreference={photo_ref}&key={GOOGLE_API_KEY}" if photo_ref else "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4"

        # Safely extract open_now data status cleanly across different structural shapes
        is_open = False
        if "opening_hours" in place and isinstance(place["opening_hours"], dict):
            is_open = place["opening_hours"].get("open_now", False)
        else:
            is_open = place.get("open_now", False)

        # Build output dictionary mapping keys EXACTLY to what Pydantic (models.py) requires
        results.append({
            "id": place.get("place_id") or place.get("id") or "fork_unknown",
            "name": place.get("name") or "Unknown Restaurant",
            "rating": float(place.get("rating") or 0.0),
            "user_ratings_total": int(place.get("user_ratings_total") or 0),
            "distance_miles": round(distance_mi, 2),
            "address": place.get("vicinity") or place.get("formatted_address") or "Address Unavailable",
            "open_now": bool(is_open),
            "cuisine_tags": place.get("types") or ["restaurant"],
            "price_level": int(place.get("price_level") or 2),
            "hero_image_url": img_url
        })
        
    return sorted(results, key=lambda x: x["distance_miles"])

def get_ai_mood_keyword(mood: str) -> str:
    """Translates high-level user moods into targeted search keyword matrices."""
    if not mood:
        return ""
    mood_map = {
        "celebration": "fine dining luxury upscale",
        "cozy": "cafe bakery warm quiet",
        "hungover": "pizza diner comfort food burger",
        "healthy": "salad vegan organic smooth",
        "adventurous": "street food authentic spicy exotic"
    }
    return mood_map.get(mood.lower(), "")