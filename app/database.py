from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

# Create client with server selection timeout to fail fast if MongoDB is not running
client = AsyncIOMotorClient(
    settings.MONGO_URI,
    serverSelectionTimeoutMS=5000  # 5 second timeout
)
db = client[settings.MONGO_DB_NAME]
