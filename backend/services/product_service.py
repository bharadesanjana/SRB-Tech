from datetime import datetime
from typing import List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from config.database import get_database
from models.product import ProductCreate, ProductUpdate


def serialize_product(product: dict) -> dict:
    """Convert MongoDB document to serializable dict."""
    product["_id"] = str(product["_id"])
    if "created_at" in product and product["created_at"]:
        product["created_at"] = product["created_at"].isoformat()
    if "updated_at" in product and product["updated_at"]:
        product["updated_at"] = product["updated_at"].isoformat()
    return product


async def get_all_products(search: Optional[str] = None, category: Optional[str] = None) -> List[dict]:
    """Get all products with optional filters."""
    db = get_database()
    query = {}
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"category": {"$regex": search, "$options": "i"}},
        ]
    if category and category != "All":
        query["category"] = category

    cursor = db.products.find(query).sort("created_at", -1)
    products = await cursor.to_list(length=1000)
    return [serialize_product(p) for p in products]


async def get_product_by_id(product_id: str) -> dict:
    """Get single product by ID."""
    db = get_database()
    try:
        oid = ObjectId(product_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid product ID")

    product = await db.products.find_one({"_id": oid})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return serialize_product(product)


async def create_product(product_data: ProductCreate) -> dict:
    """Create a new product."""
    db = get_database()
    doc = product_data.model_dump()
    doc["created_at"] = datetime.utcnow()
    doc["updated_at"] = datetime.utcnow()
    result = await db.products.insert_one(doc)
    created = await db.products.find_one({"_id": result.inserted_id})
    return serialize_product(created)


async def update_product(product_id: str, product_data: ProductUpdate) -> dict:
    """Update an existing product."""
    db = get_database()
    try:
        oid = ObjectId(product_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid product ID")

    update_fields = {k: v for k, v in product_data.model_dump().items() if v is not None}
    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_fields["updated_at"] = datetime.utcnow()
    result = await db.products.update_one({"_id": oid}, {"$set": update_fields})

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")

    updated = await db.products.find_one({"_id": oid})
    return serialize_product(updated)


async def delete_product(product_id: str) -> dict:
    """Delete a product."""
    db = get_database()
    try:
        oid = ObjectId(product_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid product ID")

    result = await db.products.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted successfully", "id": product_id}


async def get_product_stats() -> dict:
    """Get aggregated product statistics."""
    db = get_database()
    pipeline = [
        {
            "$group": {
                "_id": None,
                "total": {"$sum": 1},
                "total_value": {"$sum": {"$multiply": ["$price", "$stock"]}},
                "low_stock": {"$sum": {"$cond": [{"$lte": ["$stock", 10]}, 1, 0]}},
                "out_of_stock": {"$sum": {"$cond": [{"$eq": ["$stock", 0]}, 1, 0]}},
            }
        }
    ]
    result = await db.products.aggregate(pipeline).to_list(1)
    if result:
        stats = result[0]
        stats.pop("_id", None)
        return stats
    return {"total": 0, "total_value": 0, "low_stock": 0, "out_of_stock": 0}
