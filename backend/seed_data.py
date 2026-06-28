"""
Seed script to populate MongoDB with sample products.
Run: python seed_data.py
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime

MONGODB_URL = "mongodb://localhost:27017"
DATABASE_NAME = "srbtech"

SAMPLE_PRODUCTS = [
    {"name": "Wireless Noise-Cancelling Headphones", "price": 249.99, "stock": 45, "category": "Electronics", "material": "Plastic", "description": "Premium audio headphones with 30hr battery", "image": ""},
    {"name": "Running Shoes Pro", "price": 89.99, "stock": 8, "category": "Sports", "material": "Rubber", "description": "Lightweight running shoes for professionals", "image": ""},
    {"name": "Organic Cotton T-Shirt", "price": 24.99, "stock": 120, "category": "Clothing", "material": "Cotton", "description": "100% organic premium cotton tee", "image": ""},
    {"name": "Leather Wallet", "price": 59.99, "stock": 35, "category": "Accessories", "material": "Leather", "description": "Genuine leather bi-fold wallet with RFID protection", "image": ""},
    {"name": "Smart Watch Series X", "price": 399.99, "stock": 5, "category": "Electronics", "material": "Metal", "description": "Advanced health tracking smartwatch", "image": ""},
    {"name": "Yoga Mat Premium", "price": 39.99, "stock": 0, "category": "Sports", "material": "Rubber", "description": "Non-slip 6mm thick yoga mat", "image": ""},
    {"name": "Stainless Steel Water Bottle", "price": 34.99, "stock": 67, "category": "Accessories", "material": "Metal", "description": "24oz insulated bottle keeps drinks cold 24hrs", "image": ""},
    {"name": "Wireless Charging Pad", "price": 29.99, "stock": 23, "category": "Electronics", "material": "Plastic", "description": "15W fast wireless charger for Qi devices", "image": ""},
    {"name": "Denim Jacket Classic", "price": 79.99, "stock": 18, "category": "Clothing", "material": "Cotton", "description": "Timeless denim jacket for all seasons", "image": ""},
    {"name": "Backpack Urban Pro", "price": 109.99, "stock": 3, "category": "Accessories", "material": "Polyester", "description": "30L waterproof city backpack with USB port", "image": ""},
]


async def seed():
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    
    # Clear existing products
    await db.products.delete_many({})
    
    # Insert sample data
    for product in SAMPLE_PRODUCTS:
        product["created_at"] = datetime.utcnow()
        product["updated_at"] = datetime.utcnow()
    
    result = await db.products.insert_many(SAMPLE_PRODUCTS)
    print(f"[OK] Inserted {len(result.inserted_ids)} sample products")

    
    client.close()


if __name__ == "__main__":
    asyncio.run(seed())
