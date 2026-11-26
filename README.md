# EdTech Competitor Intelligence Agent

A web app for tracking EdTech competitors. It fetches each competitor's public website, uses Google Gemini to summarize courses, pricing, centers, faculty, and announcements, then compares the latest analysis with the previous snapshot and reports notable changes.

## Features

- Company signup and login
- Add and remove competitors
- Run an AI analysis of tracked competitor websites
- Save analysis snapshots and alert history in MongoDB
- Generate strategy suggestions for high-priority changes
- View the dashboard at desktop and mobile sizes

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- A MongoDB database (local or Atlas)
- A Google AI API key with access to Gemini

## Setup

1. Clone the repository and open a terminal in its root directory.
2. Install the project dependencies:

   ```powershell
   uv sync
   ```

3. Create a `.env` file in the project root:

   ```dotenv
   MONGO_URI="your-mongodb-connection-string"
   GOOGLE_API_KEY="your-google-ai-api-key"
   JWT_SECRET="a-long-random-secret"
   ```

   Keep `.env` private; do not commit real credentials. Use a unique, unpredictable `JWT_SECRET` rather than the development fallback.

## Run

Start the app from the project root:

```powershell
uv run uvicorn main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. Create an account, add competitors with their website URLs, and select **Run Agent Now**. The first run stores a baseline; later runs compare against it. The API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/signup` | Create a company account |
| `POST` | `/api/login` | Sign in |
| `GET` | `/api/competitors` | List the signed-in company's competitors |
| `POST` | `/api/competitors` | Add a competitor (`name`, `url`) |
| `DELETE` | `/api/competitors/{name}` | Remove a competitor |
| `POST` | `/api/run` | Analyze tracked competitors |
| `GET` | `/api/alerts` | Get saved alerts |

Except for signup and login, API endpoints require the JWT returned at login or signup in an `Authorization: Bearer <token>` header.

## Data and configuration

The app stores user accounts, competitors, analysis snapshots, and alerts in the `competitor_agent_db` MongoDB database. The Google AI integration uses the `GOOGLE_API_KEY` environment variable. The web page is served by FastAPI from `index.html`.
