
import httpx
from fastapi import APIRouter, HTTPException, Query

from app.services.firecrawl import scrape_job_page

from app.services.firecrawl import extract_job_details

router = APIRouter(
    prefix="/sources/firecrawl",
    tags=["Internet Discovery"],
)


@router.get("/scrape")
def scrape_page(
    url: str = Query(..., min_length=10, max_length=2048),
):
    try:
        return scrape_job_page(url)

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))

    except httpx.HTTPStatusError as error:
        status = error.response.status_code

        if status == 401:
            detail = "Firecrawl authentication failed."
        elif status == 402:
            detail = "Firecrawl credits are insufficient."
        elif status == 429:
            detail = "Firecrawl rate limit reached."
        else:
            detail = f"Firecrawl returned HTTP {status}."

        raise HTTPException(status_code=502, detail=detail)

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to Firecrawl.",
        )

@router.get("/extract-job")
def extract_job(
    url: str = Query(..., min_length=10, max_length=2048),
):
    try:
        return extract_job_details(url)

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))

    except httpx.HTTPStatusError as error:
        status = error.response.status_code

        if status == 401:
            detail = "Firecrawl authentication failed."
        elif status == 402:
            detail = "Firecrawl credits are insufficient."
        elif status == 429:
            detail = "Firecrawl rate limit reached."
        else:
            detail = f"Firecrawl returned HTTP {status}."

        raise HTTPException(status_code=502, detail=detail)

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to Firecrawl.",
        )
