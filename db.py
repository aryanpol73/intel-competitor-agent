import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(os.getenv("MONGO_URI"))
db = client["competitor_agent_db"]

if __name__ == "__main__":
    client.admin.command("ping")
    print("✅ Connected to MongoDB Atlas successfully!")