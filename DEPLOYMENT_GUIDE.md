# Deployment Guide

This guide covers running the project locally and deploying it free on Render.com.

---

## Part A — Run Locally

### 1. Install prerequisites
- **Python 3.12+** from python.org (check "Add Python to PATH" on Windows)
- **PostgreSQL** from postgresql.org/download (includes pgAdmin 4)
  - During install, set the `postgres` user password to: `password`
  - Keep the default port `5432`

### 2. Create the database
Open **pgAdmin 4** → expand Servers → PostgreSQL → right-click **Databases**
→ Create → Database → name it exactly: `complaintdb` → Save.

(Or via command line: `psql -U postgres -c "CREATE DATABASE complaintdb;"`)

### 3. Install dependencies and run
Open a terminal inside the project folder (where `run.py` is) and run:

```
pip install -r requirements.txt
python init_db.py
python run.py
```

`init_db.py` creates all tables and seeds sample data.
`run.py` starts the development server.

### 4. Open the app
Go to **http://localhost:5000**

### 5. Login
- Admin: `admin@cms.com` / `Admin@123`
- User: `deepak@cms.com` / `User@123`

### 6. View data in pgAdmin
Expand: `complaintdb → Schemas → public → Tables`. Right-click any table
(e.g. `complaints`) → **View/Edit Data → All Rows**.

> If your local `postgres` password is NOT `password`, either change it in
> `app/config.py`, or create a `.env` file (copy from `.env.example`) and set
> your real `DATABASE_URL`.

---

## Part B — Deploy on Render.com (with PostgreSQL)

The included `render.yaml` automatically creates a free PostgreSQL database and
connects it to the app, so there is nothing to configure manually.

### 1. Push the code to GitHub
- Create a free account at github.com
- Create a new repository (e.g. `complaint-management-system`)
- Upload all the project files (use GitHub Desktop for folders, or drag-and-drop)

### 2. Deploy via Blueprint
- Go to render.com → sign up with GitHub
- Click **New +** → **Blueprint**
- Select your repository → Render reads `render.yaml`
- Click **Apply**

Render will:
1. Create a free PostgreSQL database (`complaint-db`)
2. Install the dependencies
3. Run `init_db.py` to create tables and seed data
4. Start the app with Gunicorn

### 3. Wait and open
After 3–5 minutes you'll see **Live** and a URL like
`https://complaint-management-system.onrender.com`.

### 4. Why there will be no deploy error
- `runtime.txt` and `PYTHON_VERSION` pin **Python 3.12.7** (avoids the Python 3.14
  / psycopg2 build error)
- `psycopg2-binary==2.9.10` is a stable wheel compatible with 3.12
- `render.yaml` wires `DATABASE_URL` automatically, and the start command
  normalizes `postgres://` → `postgresql://`

### Notes
- Free tier databases expire after ~30 days and the web service sleeps after
  15 minutes of inactivity (first request then takes ~30–50 s to wake).
- To view the **live** database from your computer, copy the **External Database
  URL** from the Render database page and register it as a new server in pgAdmin
  (use the host ending in `.render.com`, port `5432`, the given user/password,
  and database `complaintdb`).
