from motor.motor_asyncio import AsyncIOMotorClient
from config.settings import settings

client: AsyncIOMotorClient = None
db = None


async def connect_to_mongo():
    """Create database connection."""
    global client, db
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.DATABASE_NAME]
    # Ensure indexes
    await db.products.create_index("name")
    await db.products.create_index("category")
    await db.users.create_index("email", unique=True)
    # chat_history indexes
    await db.chat_history.create_index("user_id")
    await db.chat_history.create_index("session_id")
    await db.chat_history.create_index([("user_id", 1), ("timestamp", -1)])
    print(f"[OK] Connected to MongoDB: {settings.DATABASE_NAME}")


async def close_mongo_connection():
    """Close database connection."""
    global client
    if client:
        client.close()
        print("[DISCONNECTED] MongoDB connection closed")


def get_database():
    """Get database instance."""
    return db
