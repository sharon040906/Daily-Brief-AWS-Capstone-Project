# The Daily Brief — API Rate Limiting & Input Validation Gateway

A local prototype of a protected news-style API. The news feed is synthetic and randomly generated; no external news API is called.

## Features
- Individual API keys for users
- Required JSON input validation
- 5 requests per user in any rolling 60 seconds
- HTTP 400 for invalid input, 401 for missing/invalid API key, 429 for rate limit exceeded
- SQLite request logging
- News-themed Streamlit dashboard
- Random synthetic news headlines and sample metadata

## 1. Install
Open a terminal in this folder:

```bash
python -m pip install -r requirements.txt
```

## 2. Start the API
In terminal 1:

```bash
python -m uvicorn main:app --reload
```

API health check: http://127.0.0.1:8000/health

## 3. Start the dashboard
In terminal 2, from the same folder:

```bash
python -m streamlit run dashboard.py
```

Dashboard: http://localhost:8501

## 4. Test
1. Generate an API key in the dashboard.
2. Copy the key.
3. In API Control Room, paste the key and send a request.
4. Send more than 5 requests during the same clock-minute window to see HTTP 429.
5. Try an invalid request from an API client (e.g. Swagger at http://127.0.0.1:8000/docs) to see HTTP 400.

Request contract:

```json
{"category": "Technology"}
```

Allowed categories: Technology, Business, Science, Sports, World, All.

## Notes
- The database file `gateway.db` is created automatically in this folder.
- The request limit is configured in `main.py` with `REQUEST_LIMIT = 5`.
- This is a local prototype. SQLite is used locally; AWS DynamoDB, Lambda, IAM and CloudWatch are for the later deployment phase.
- The local fixed window is aligned to the current clock minute. For a production concurrent system, implement atomic rate-limit updates in DynamoDB.
