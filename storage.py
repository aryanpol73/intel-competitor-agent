from datetime import datetime
from db import db

# Two collections (like tables) in MongoDB
competitors_col = db["competitors"]
snapshots_col = db["snapshots"]
alerts_col = db["alerts"]

def load_previous_state(user_email,company_name):
    doc = snapshots_col.find_one({"user_email":user_email,"company_name": company_name}, {"_id": 0})
    return doc  
    # Returns {"company_name": ..., "last_checked": ..., "analysis": ...} or None

def save_current_state(user_email,company_name, analysis):
    snapshots_col.update_one(
        {"user_email": user_email,"company_name": company_name},
        {"$set": {"last_checked": datetime.now().isoformat(), "analysis": analysis}},
        upsert=True
    )

def get_competitors_list(user_email):
    docs = competitors_col.find({"user_email": user_email,}, {"_id": 0})
    return {doc["name"]: doc["url"] for doc in docs}

def save_competitor(user_email,name, url):
    competitors_col.update_one(
        {"user_email": user_email,"name": name},
        {"$set": {"url": url}},
        upsert=True
    )

def delete_competitor(user_email, name):
    competitors_col.delete_one({"user_email": user_email, "name": name})
    snapshots_col.delete_one({"user_email": user_email, "company_name": name})

def save_alert(user_email, company_name, severity, changes, strategy=""):
    alerts_col.insert_one({
        "user_email": user_email,
        "company_name": company_name,
        "severity": severity,
        "changes": changes,
        "strategy": strategy,
        "timestamp": datetime.now().isoformat()
    })

def get_alerts(user_email):
    docs = alerts_col.find({"user_email": user_email}, {"_id": 0}).sort("timestamp", -1).limit(20)
    return list(docs)