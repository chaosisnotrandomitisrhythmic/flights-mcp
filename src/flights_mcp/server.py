"""Flight search MCP server powered by SerpAPI Google Flights."""

import json
import os

from fastmcp import FastMCP

from .tools import search_flights, get_booking_options

mcp = FastMCP(
    name="flights-mcp",
    instructions="""Flight search using Google Flights data (via SerpAPI).

    **Workflow:**
    1. Use search_flights to find flights for a route and date
    2. Use get_booking_options with a booking_token to get actual booking links

    **Tips:**
    - Use stops=1 for nonstop flights only
    - sort_by: 1=top flights, 2=price, 3=departure time, 5=duration
    - Default currency is EUR
    - Results include best_flights (Google's picks) and other_flights
    - Each flight has a booking_token — pass it to get_booking_options for booking URLs
    - Airport codes: MAD=Madrid, BER=Berlin, MUC=Munich, BCN=Barcelona, etc.
    """,
)


@mcp.tool(annotations={"title": "Search Flights", "readOnlyHint": True})
def mcp_search_flights(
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
) -> str:
    """Search for flights on a specific route and date.

    Args:
        departure: Departure airport IATA code (e.g. MAD, BER, MUC)
        arrival: Arrival airport IATA code (e.g. BER, MAD, LHR)
        date: Departure date in YYYY-MM-DD format
        return_date: Optional return date in YYYY-MM-DD format (omit for one-way)
        passengers: Number of adult passengers (default 1)
        stops: Stop filter — 1=nonstop only, 2=1 stop max, 3=2 stops max (default: any)
        travel_class: 1=economy, 2=premium economy, 3=business, 4=first (default 1)
        sort_by: Sort order — 1=top flights, 2=price, 3=departure time, 4=arrival time, 5=duration
        currency: Price currency ISO code (default EUR)
        max_price: Maximum price filter in the specified currency

    Returns:
        JSON with best_flights, other_flights arrays, and Google Flights URL
    """
    result = search_flights(
        departure=departure,
        arrival=arrival,
        date=date,
        return_date=return_date,
        passengers=passengers,
        stops=stops,
        travel_class=travel_class,
        sort_by=sort_by,
        currency=currency,
        max_price=max_price,
    )
    return json.dumps(result, indent=2)


@mcp.tool(annotations={"title": "Get Booking Options", "readOnlyHint": True})
def mcp_get_booking_options(
    booking_token: str,
    currency: str = "EUR",
) -> str:
    """Get booking links and prices for a specific flight.

    Use the booking_token from a search result to get actual booking URLs
    from airlines and travel agencies.

    Args:
        booking_token: The booking_token from a flight in search results
        currency: Price currency ISO code (default EUR)

    Returns:
        JSON with booking_options array containing provider, price, and booking URL
    """
    result = get_booking_options(
        booking_token=booking_token,
        currency=currency,
    )
    return json.dumps(result, indent=2)


def run_server() -> None:
    transport = os.environ.get("MCP_TRANSPORT", "stdio")
    if transport == "stdio":
        mcp.run()
    elif transport == "http":
        mcp.run(transport="http", host="0.0.0.0", port=8001)
