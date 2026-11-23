import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Import functions from our newly created files
from agent import run_competitor_agent
from storage import load_previous_state, save_current_state, get_competitors_list, save_competitor
from fastapi import FastAPI, HTTPException, Header
from auth import register_company, authenticate_company, decode_token
from storage import load_previous_state, save_current_state, get_competitors_list, save_competitor, delete_competitor, save_alert, get_alerts

load_dotenv()

app = FastAPI()

class CompetitorInput(BaseModel):
    name: str
    url: str

class SignupInput(BaseModel):
    company_name: str
    email: str
    password: str

class LoginInput(BaseModel):
    email: str
    password: str

def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not logged in")
    token = authorization.split(" ")[1]
    user = decode_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user

# @app.get("/")
# def serve_frontend():
#     return FileResponse("index.html")

@app.get("/")
def serve_frontend():
    return FileResponse("index.html", headers={"Cache-Control": "no-store"})

@app.get("/api/competitors")
def get_competitors(authorization: str = Header(None)):
    user = get_current_user(authorization)
    return get_competitors_list(user["email"])

@app.post("/api/competitors")
def add_competitor(comp: CompetitorInput, authorization: str = Header(None)):
    user = get_current_user(authorization)
    save_competitor(user["email"], comp.name, comp.url)
    return {"status": "success"}

@app.delete("/api/competitors/{name}")
def remove_competitor(name: str, authorization: str = Header(None)):
    user = get_current_user(authorization)
    delete_competitor(user["email"], name)
    return {"status": "deleted"}

@app.post("/api/signup")
def signup(data: SignupInput):
    token, error = register_company(data.company_name, data.email, data.password)
    if error:
        raise HTTPException(status_code=400, detail=error)
    return {"token": token, "company_name": data.company_name}

@app.post("/api/login")
def login(data: LoginInput):
    result, error = authenticate_company(data.email, data.password)
    if error:
        raise HTTPException(status_code=401, detail=error)
    return result

@app.get("/api/alerts")
def fetch_alerts(authorization: str = Header(None)):
    user = get_current_user(authorization)
    return get_alerts(user["email"])

@app.post("/api/run")
def run_agent(authorization: str = Header(None)):
    user = get_current_user(authorization)
    competitors = get_competitors_list(user["email"])
    log_output = "🚀 Starting LangGraph Competitor Agent...\n\n"

    for company_name, url in competitors.items():
        log_output += f"Checking {company_name}...\n"
        previous_state = load_previous_state(user["email"], company_name)
        prev_analysis = previous_state["analysis"] if previous_state else None

        result = run_competitor_agent(company_name, url, prev_analysis)
        log_output += f"{result['final_output']}\n\n"
        if result.get("severity") in ["HIGH", "LOW"]:
            save_alert(user["email"], company_name, result["severity"], result.get("changes", ""), result.get("strategy_advice", ""))

        if result.get("current_analysis"):
            save_current_state(user["email"], company_name, result["current_analysis"])

    return {"log_output": log_output}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)