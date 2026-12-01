
import httpx

from fastapi import APIRouter, HTTPException, Query

from app.services.firecrawl import search_web

router = APIRouter(
    prefix="/sources/firecrawl",
    tags=["Internet Discovery"],
)


@router.get("/search")
def internet_search(
    q: str = Query(
        default="Cloud Engineer jobs Kenya remote",
        min_length=5,
        max_length=300,
    ),
    limit: int = Query(default=5, ge=1, le=10),
):
    try:
        return search_web(q, limit)

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        )

    except httpx.HTTPStatusError as error:
        status = error.response.status_code

        if status == 401:
            detail = "Firecrawl authentication failed. Check the API key."

        elif status == 402:
            detail = "Firecrawl credits or account balance are insufficient."

        elif status == 429:
            detail = "Firecrawl rate limit reached. Try again later."

        else:
            detail = f"Firecrawl returned HTTP {status}."

        raise HTTPException(status_code=502, detail=detail)

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to Firecrawl.",
        )
