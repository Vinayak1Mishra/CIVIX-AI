# Deploy CIVIX AI on Vercel (simple steps)

One Vercel project runs everything: the website (React), the API (FastAPI), the AI models and the
route planner. Nothing was removed from the project. Render and Docker still work as before.

**You need:** the Vercel account that will own the site, a GitHub account, and a free Postgres database
(Neon, added from inside Vercel in step 4).

---

## Step 1. Put the project on GitHub

1. Unzip the project.
2. On GitHub create a **new repository** in the account that the Vercel account is connected to.
3. Upload / push the whole folder (the folder that contains `vercel.json`).

> Vercel's free (Hobby) plan can only deploy repositories that belong to the connected GitHub account,
> or public ones. If the repository is in someone else's account, fork it or make it public.

*No GitHub? Use the command line instead: run `npm i -g vercel`, then `vercel login`, then `vercel --prod`
inside the project folder, and skip step 2.*

## Step 2. Import it in Vercel

1. Vercel dashboard > **Add New > Project** > choose the repository > **Import**.
2. **Do not change anything** in Build and Output Settings. `vercel.json` already sets them.
   (Framework shows **Vite**. Root Directory stays `./`.)
3. Do **not** press Deploy yet. Open **Environment Variables** first (step 3).

## Step 3. Add environment variables

Add these before the first deploy:

| Name | Value | Why |
|---|---|---|
| `SECRET_KEY` | any long random text (40+ characters) | signs the login tokens |
| `VERCEL_SUPPORT_LARGE_FUNCTIONS` | `1` | lets the function hold the AI packages and models (about 600 MB) |
| `STAFF_ACCESS_CODE` | a code you choose (optional) | lets workers/admins register themselves |
| `SEED_DEMO_DATA` | `true` (optional, already the default on Vercel) | creates the demo accounts and sample complaints |

## Step 4. Add the database (important)

Vercel functions cannot keep files, so data and photos live in Postgres.

1. In the project open **Storage > Create Database > Neon** (free plan is enough).
2. Connect it to this project for **all environments**. Vercel adds `DATABASE_URL` for you.

Without this step the site still starts, but on a temporary database that is erased often, so logins
and complaints will disappear.

## Step 5. Deploy

Press **Deploy** (or **Redeploy** if you already did). The first build takes about 3 to 6 minutes.

## Step 6. First visit (once)

1. Open `https://YOUR-SITE.vercel.app/api/ai/status`. The first time it creates the tables and the demo
   data, which takes 10 to 40 seconds. It should show `"ai_mode": "real"` and `"database": "PostgreSQL"`.
2. Open the site and sign in with the demo buttons on the login page, or:

| Role | Email | Password |
|---|---|---|
| Admin | admin@civix.demo | Admin@123 |
| Citizen | citizen1@civix.demo | Citizen@123 |
| Worker | worker1@civix.demo | Worker@123 |

## Step 7. Quick check

- [ ] `/health` shows `{"status":"healthy"}`
- [ ] `/api/ai/status` shows `ai_mode: real` and `database: PostgreSQL`
- [ ] Login works for admin, citizen and worker; a wrong password is refused
- [ ] Report a complaint with a photo: the AI check runs and the photo is shown
- [ ] Refresh a deep link such as `/admin/dashboard`: the page opens (no 404)
- [ ] `/demo` (public guided demo and mock test) works without logging in

---

## If something goes wrong

| What you see | What to do |
|---|---|
| Build error: *exceeds the maximum uncompressed size* | Add `VERCEL_SUPPORT_LARGE_FUNCTIONS` = `1` (step 3), make sure **Settings > Functions > Fluid Compute** is on, then redeploy |
| Login says "session expired" again and again, or demo accounts vanish | `DATABASE_URL` is missing. Do step 4 and redeploy |
| "Invalid email or password" for a demo account just after deploying | Open `/api/ai/status` once (step 6), wait for it to finish, try again |
| `503 The database is not reachable` | Check the Neon database is connected to this project, then redeploy |
| First photo check is slow | The AI models load on the first request after a quiet period. Later checks are fast |
| Notifications appear after a few seconds | On Vercel they refresh every 15 seconds (there is no always-on server for live push) |

## What was changed for Vercel (nothing removed)

- `vercel.json`, `api/index.py`, `requirements.txt`, `.python-version`: tell Vercel how to build and run it.
- `backend/app/config.py`, `database/connection.py`, `main.py`: on Vercel use Postgres from `DATABASE_URL`
  (or `POSTGRES_URL`), keep login keys stable across instances, keep the database set-up safe when several
  instances start together, and fall back to a temporary database instead of crashing if none is set.
- `frontend`: very large photos are shrunk in the browser first (Vercel accepts uploads up to 4.5 MB);
  notifications refresh every 15 seconds on Vercel instead of a live WebSocket.
- Same API, same AI models, same pages, same roles and login.
