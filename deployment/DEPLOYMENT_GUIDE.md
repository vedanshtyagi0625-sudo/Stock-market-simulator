# Cloud Deployment Guide – Stock Market Portfolio Simulator

This guide covers deploying the **Stock Market Portfolio Simulator** to Python-compatible cloud hosting platforms (Render, Railway, PythonAnywhere, or Docker-based cloud hosts).

---

## 1. Local Verification Before Deployment

Ensure all unit and integration tests pass locally:

```bash
./venv/bin/python -m unittest discover -s tests -v
```

Start the local server at `http://127.0.0.1:5000`:

```bash
./venv/bin/python app.py
```

---

## 2. Deploying to Render.com (Recommended Blueprint)

1. Push the `stock-portfolio-simulator/` folder to a GitHub repository.
2. In the Render Dashboard, click **New + → Blueprint** and connect your repository, or create a **New Web Service**:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4`
3. Optional Environment Variables:
   - `FLASK_SECRET_KEY`: Random secret string
   - `GEMINI_API_KEY` or `OPENAI_API_KEY`: Optional key for cloud LLM responses in the AI Financial Learning Assistant
   - `DATABASE_PATH`: Path to persistent disk SQLite file (e.g., `/var/data/portfolio_simulator.db` if a Render Persistent Disk is attached; defaults to `database/portfolio_simulator.db`)

---

## 3. Deploying with Docker (Fly.io / Cloud Run / Railway)

Build and run the container using `deployment/Dockerfile`:

```bash
docker build -f deployment/Dockerfile -t stock-portfolio-simulator .
docker run -p 5000:5000 stock-portfolio-simulator
```

---

## 4. Deploying to PythonAnywhere

1. Upload the project folder to `/home/<username>/stock-portfolio-simulator`.
2. Create a virtualenv and install dependencies:
   ```bash
   mkvirtualenv --python=/usr/bin/python3.11 portfolio-env
   pip install -r requirements.txt
   ```
3. In the **Web** tab on PythonAnywhere, set the WSGI configuration file to import `app` from `app.py`:
   ```python
   import sys
   path = '/home/<username>/stock-portfolio-simulator'
   if path not in sys.path:
       sys.path.append(path)
   from app import app as application
   ```
