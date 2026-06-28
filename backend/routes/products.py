from typing import Optional
from fastapi import APIRouter, Depends, Query
from models.product import ProductCreate, ProductUpdate
from services import product_service
from utils.jwt_handler import get_current_user

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("/stats")
async def get_stats(current_user: dict = Depends(get_current_user)):
    """Get aggregated product statistics."""
    return await product_service.get_product_stats()


@router.get("/")
async def get_products(
    search: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
):
    """Get all products with optional search and category filters."""
    return await product_service.get_all_products(search=search, category=category)


@router.get("/{product_id}")
async def get_product(product_id: str, current_user: dict = Depends(get_current_user)):
    """Get a single product by ID."""
    return await product_service.get_product_by_id(product_id)


@router.post("/", status_code=201)
async def create_product(
    product: ProductCreate,
    current_user: dict = Depends(get_current_user),
):
    """Create a new product."""
    return await product_service.create_product(product)


@router.put("/{product_id}")
async def update_product(
    product_id: str,
    product: ProductUpdate,
    current_user: dict = Depends(get_current_user),
):
    """Update an existing product."""
    return await product_service.update_product(product_id, product)


@router.delete("/{product_id}")
async def delete_product(
    product_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Delete a product."""
    return await product_service.delete_product(product_id)
