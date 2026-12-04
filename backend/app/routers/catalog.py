"""Поиск во внешних каталогах."""

from typing import Literal

from fastapi import APIRouter, Depends, Query

from app import catalog
from app.schemas import CatalogResult
from app.security import current_user

router = APIRouter(prefix="/api/catalog", tags=["catalog"], dependencies=[Depends(current_user)])


@router.get("/{item_type}", response_model=list[CatalogResult])
def search(item_type: Literal["track", "movie"], q: str = Query(min_length=1, max_length=100)):
    return catalog.search(item_type, q)
