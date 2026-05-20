# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false

import logging
from typing import Annotated, Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from src.config import Settings, get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["v1"])


def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


def get_settings_dep() -> Settings:
    return get_settings()


def _error_detail(response: httpx.Response) -> Any:
    try:
        return response.json()
    except Exception:
        return response.text


@router.get("/pokemon/{name}")
async def get_pokemon(
    name: str,
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
    settings: Annotated[Settings, Depends(get_settings_dep)],
) -> dict[str, Any]:
    """Fetch a Pokémon by name from the public PokéAPI (pokeapi.co)."""
    base = settings.pokeapi_base_url.rstrip("/")
    url = f"{base}/pokemon/{name.lower()}"
    try:
        r = await client.get(url)
    except httpx.RequestError as exc:
        logger.warning("PokéAPI request failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to reach PokéAPI.",
        ) from exc

    if r.status_code == status.HTTP_404_NOT_FOUND:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pokémon not found: {name!r}",
        )
    if r.is_error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=_error_detail(r),
        )
    return r.json()


@router.get("/bar/cache/{key:path}")
async def proxy_bar_app_cache(
    key: str,
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
    settings: Annotated[Settings, Depends(get_settings_dep)],
) -> Response:
    """Forward to bar-app's Redis cache lookup: GET /v1/cache/{key}."""
    base = settings.bar_app_base_url.rstrip("/")
    url = f"{base}/v1/cache/{key}"
    try:
        r = await client.get(url)
    except httpx.RequestError as exc:
        logger.warning("bar-app cache request failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to reach bar-app.",
        ) from exc

    content_type = r.headers.get("content-type", "application/json")
    return Response(content=r.content, status_code=r.status_code, media_type=content_type)
