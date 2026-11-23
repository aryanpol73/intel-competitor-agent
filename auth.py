import os
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from db import db

load_dotenv()

users_col = db["users"]
JWT_SECRET = os.getenv("JWT_SECRET", "fallback_secret")

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

def create_token(email: str, company_name: str) -> str:
    payload = {
        "email": email,
        "company_name": company_name,
        "exp": datetime.now(timezone.utc) + timedelta(days=7)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def decode_token(token: str):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except Exception:
        return None

def register_company(company_name: str, email: str, password: str):
    if users_col.find_one({"email": email}):
        return None, "Email already registered."
    
    users_col.insert_one({
        "company_name": company_name,
        "email": email,
        "password": hash_password(password),
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    token = create_token(email, company_name)
    return token, None

def authenticate_company(email: str, password: str):
    user = users_col.find_one({"email": email})
    if not user or not verify_password(password, user["password"]):
        return None, "Invalid email or password."
    
    token = create_token(user["email"], user["company_name"])
    return {"token": token, "company_name": user["company_name"]}, None