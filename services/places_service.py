"""
Google Places Servisi — yaxın aptek və xəstəxana axtarışı.
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

PLACES_API_KEY = os.getenv("GOOGLE_PLACES_API_KEY", "")
PLACES_URL     = "https://maps.googleapis.com/maps/api/place"


def find_nearby_pharmacies(city: str, district: str = "", limit: int = 8) -> dict:
    """
    Şəhər + rayon üzrə yaxın aptekləri axtarır.
    Qaytarır: {"success": True, "places": [...]}
    """
    query = f"eczane {city}"
    if district:
        query += f" {district}"
    return _text_search(query, "pharmacy", limit)


def find_nearby_hospitals(city: str, district: str = "", limit: int = 5) -> dict:
    """Şəhərdəki xəstəxanaları axtarır."""
    query = f"hospital {city}"
    if district:
        query += f" {district}"
    return _text_search(query, "hospital", limit)


def find_places_by_specialty(specialty_az: str, city: str) -> dict:
    """
    İxtisasa görə klinika/həkim axtarışı.
    specialty_az: "kardioloq", "nevroloq" və s.
    """
    query = f"{specialty_az} klinika {city}"
    return _text_search(query, "doctor", limit=6)


def _text_search(query: str, place_type: str = None, limit: int = 8) -> dict:
    """Google Places Text Search API-yə sorğu göndər."""
    if not PLACES_API_KEY:
        return {"success": False, "error": "Google Places API key tapılmadı."}

    try:
        params = {
            "query":   query,
            "key":     PLACES_API_KEY,
            "language": "az",
        }
        if place_type:
            params["type"] = place_type

        resp = requests.get(f"{PLACES_URL}/textsearch/json", params=params, timeout=10)
        data = resp.json()

        if data.get("status") not in ("OK", "ZERO_RESULTS"):
            return {"success": False, "error": f"Places API: {data.get('status')}"}

        places = []
        for p in data.get("results", [])[:limit]:
            opening = p.get("opening_hours", {})
            places.append({
                "place_id":    p.get("place_id", ""),
                "name":        p.get("name", ""),
                "address":     p.get("formatted_address", ""),
                "rating":      p.get("rating"),
                "rating_count": p.get("user_ratings_total", 0),
                "open_now":    opening.get("open_now"),
                "lat":         p.get("geometry", {}).get("location", {}).get("lat"),
                "lng":         p.get("geometry", {}).get("location", {}).get("lng"),
                "types":       p.get("types", []),
            })

        return {"success": True, "places": places, "total": len(places)}

    except Exception as e:
        return {"success": False, "error": str(e)}


def get_place_details(place_id: str) -> dict:
    """
    Konkret bir yerin detallı məlumatını qaytarır
    (telefon nömrəsi, iş saatları, vebsayt).
    """
    if not PLACES_API_KEY:
        return {"success": False, "error": "API key tapılmadı."}
    try:
        params = {
            "place_id": place_id,
            "fields":   "name,formatted_phone_number,opening_hours,website,formatted_address",
            "key":      PLACES_API_KEY,
            "language": "az",
        }
        resp = requests.get(f"{PLACES_URL}/details/json", params=params, timeout=10)
        data = resp.json()
        if data.get("status") != "OK":
            return {"success": False, "error": data.get("status")}
        return {"success": True, "detail": data.get("result", {})}
    except Exception as e:
        return {"success": False, "error": str(e)}