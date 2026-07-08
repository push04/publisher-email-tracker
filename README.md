# Publisher Email Tracking Server

Flask-based tracking pixel server for email open tracking. Logs opens to SQLite database.

## Deploy to Render

1. Push this repo to GitHub
2. Go to https://render.com → Sign up → New Web Service
3. Connect this repo
4. Build Command: `pip install -r requirements.txt`
5. Start Command: `gunicorn app:app`
6. Free tier is sufficient

## API

- `GET /track/<id>.png` — Tracking pixel (1x1 transparent GIF)
- `GET /stats` — HTML table of opens
- `GET /stats.json` — JSON API of opens
- `GET /` — Dashboard

## Local

```
pip install -r requirements.txt
python app.py
```
