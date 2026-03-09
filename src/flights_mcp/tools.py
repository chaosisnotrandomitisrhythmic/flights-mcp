"""Pure business logic for flight search via SerpAPI Google Flights."""

import os
import requests


SERPAPI_BASE = "https://serpapi.com/search.json"


def _get_api_key() -> str:
    api_key = os.environ.get("SERPAPI_API_KEY")
    if not api_key:
        raise ValueError("SERPAPI_API_KEY not found in environment")
    return api_key


def _serpapi_request(params: dict) -> dict:
    """Make a request to SerpAPI."""
    params["engine"] = "google_flights"
    params["api_key"] = _get_api_key()
    resp = requests.get(SERPAPI_BASE, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _format_flight(flight: dict) -> dict:
    """Extract the useful fields from a flight result."""
    legs = []
    for leg in flight.get("flights", []):
        legs.append({
            "airline": leg.get("airline"),
            "flight_number": leg.get("flight_number"),
            "departure": {
                "airport": leg.get("departure_airport", {}).get("id"),
                "name": leg.get("departure_airport", {}).get("name"),
                "time": leg.get("departure_airport", {}).get("time"),
            },
            "arrival": {
                "airport": leg.get("arrival_airport", {}).get("id"),
                "name": leg.get("arrival_airport", {}).get("name"),
                "time": leg.get("arrival_airport", {}).get("time"),
            },
            "duration_min": leg.get("duration"),
            "airplane": leg.get("airplane"),
            "travel_class": leg.get("travel_class"),
            "legroom": leg.get("legroom"),
        })

    layovers = []
    for lo in flight.get("layovers", []):
        layovers.append({
            "airport": lo.get("id"),
            "name": lo.get("name"),
            "duration_min": lo.get("duration"),
            "overnight": lo.get("overnight", False),
        })

    return {
        "legs": legs,
        "layovers": layovers,
        "total_duration_min": flight.get("total_duration"),
        "price": flight.get("price"),
        "type": flight.get("type"),
        "carbon_emissions": flight.get("carbon_emissions"),
        "booking_token": flight.get("booking_token"),
    }


def search_flights(
    departure: str,
    arrival: str,
    date: str,
    return_date: str | None = None,
    passengers: int = 1,
    stops: int | None = None,
    travel_class: int = 1,
    sort_by: int = 1,
    currency: str = "EUR",
    max_price: int | None = None,
) -> dict:
    """Search for flights using Google Flights via SerpAPI.

    Args:
        departure: Departure airport code (e.g. MAD)
        arrival: Arrival airport code (e.g. BER)
        date: Departure date YYYY-MM-DD
        return_date: Return date YYYY-MM-DD (omit for one-way)
        passengers: Number of adult passengers
        stops: 0=any, 1=nonstop, 2=1 stop or fewer, 3=2 stops or fewer
        travel_class: 1=economy, 2=premium economy, 3=business, 4=first
        sort_by: 1=top, 2=price, 3=departure time, 4=arrival time, 5=duration
        currency: Currency code (default EUR)
        max_price: Maximum price filter
    """
    params = {
        "departure_id": departure.upper(),
        "arrival_id": arrival.upper(),
        "outbound_date": date,
        "type": 2 if return_date is None else 1,
        "adults": passengers,
        "travel_class": travel_class,
        "sort_by": sort_by,
        "currency": currency,
        "hl": "en",
        "gl": "es",
    }
    if return_date:
        params["return_date"] = return_date
    if stops is not None:
        params["stops"] = stops
    if max_price is not None:
        params["max_price"] = max_price

    try:
        data = _serpapi_request(params)
    except Exception as e:
        return {"error": f"Flight search failed: {str(e)}"}

    best = [_format_flight(f) for f in data.get("best_flights", [])]
    other = [_format_flight(f) for f in data.get("other_flights", [])]

    result = {
        "best_flights": best,
        "other_flights": other,
        "search_url": data.get("search_metadata", {}).get("google_flights_url"),
    }

    if "price_insights" in data:
        result["price_insights"] = data["price_insights"]

    return result


def get_booking_options(booking_token: str, currency: str = "EUR") -> dict:
    """Get booking options for a specific flight using its booking token.

    Args:
        booking_token: Token from a flight search result
        currency: Currency code (default EUR)
    """
    params = {
        "booking_token": booking_token,
        "currency": currency,
        "hl": "en",
    }
    try:
        data = _serpapi_request(params)
    except Exception as e:
        return {"error": f"Booking lookup failed: {str(e)}"}

    options = []
    for book in data.get("booking_options", []):
        options.append({
            "provider": book.get("book_with"),
            "price": book.get("price"),
            "url": book.get("booking_request", {}).get("url"),
            "baggage": book.get("baggage_prices"),
        })

    return {
        "booking_options": options,
        "search_url": data.get("search_metadata", {}).get("google_flights_url"),
    }
