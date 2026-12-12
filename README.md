# JU-BUS: Jahangirnagar University Transport Portal

A FastAPI + MySQL web app for Jahangirnagar University transport. Students can see buses moving on a live map, search routes, check driver contacts, read notices and send complaints. Drivers share their bus's GPS position straight from their phone browser, so no app install is needed.

<!-- DEMO: drag your demo.gif onto this line in GitHub's editor -->

## Features

- **Live bus map:** drivers share GPS from their phone and students watch the buses move on a Leaflet map that updates every 4 seconds
- **Three roles:** student, driver and admin, with JWT login
- **Route search** by destination (Uttara, Mirpur, Bangobazar, Chandra)
- **Driver contacts** for each route
- **Notice board** (admins post, everyone reads)
- **Complaints** (students submit and track status)

## How live tracking works

```
Driver's phone                 FastAPI server                Student's browser
───────────────                ──────────────                ─────────────────
watchPosition() ──POST every──▶ /api/driver/location          
(Geolocation API)   4 seconds   saves latest position  ◀──GET every 4s── /api/live/buses
                                (bus_locations table)          Leaflet map moves the 🚌
```

- Only **driver accounts** can send locations. Drivers can't sign up publicly; an admin creates their logins (or `seed.py` does for demos).
- Only each bus's **latest** position is stored, and it's overwritten on every update. A bus disappears from the map when the driver taps **Stop sharing** or stops sending updates for 60 seconds.

## Tech stack

| Layer | Tech |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Pydantic, JWT (python-jose), bcrypt |
| Database | MySQL |
| Frontend | HTML, CSS, vanilla JavaScript, Leaflet.js + OpenStreetMap, Geolocation API |

## Run it locally

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
2. **Create the database** in MySQL:
   ```sql
   CREATE DATABASE ju_transport;
   ```
3. **Configure:** copy `.env.example` to `.env` and set your MySQL password and a `SECRET_KEY`.
4. **Load sample data** (this resets the tables):
   ```bash
   python seed.py
   ```
5. **Start the server** from the project folder:
   ```bash
   uvicorn backend.main:app --reload --host 0.0.0.0
   ```
6. Open **http://127.0.0.1:8000/**

### Sample logins (from `seed.py`)

| Role | Email | Password |
|---|---|---|
| Student | student1@juniv.edu | password123 |
| Driver | driver.uttara@juniv.edu | driver123 |
| Admin | admin@juniv.edu | admin123 |

## Testing GPS on a real phone

Browsers only give GPS to pages served over **HTTPS** (or `localhost`). To test from a phone, expose your local server through an HTTPS tunnel, for example:

```bash
cloudflared tunnel --url http://localhost:8000
# or
ngrok http 8000
```

Open the `https://…` link on the phone, log in as a driver and tap **Start sharing location**. Then log in as a student on your laptop and open **Live Map**.

> Keep the driver page open with the screen on. Mobile browsers pause GPS when the page is in the background.

## Demo without a phone

`simulate_bus.py` drives buses along real routes (Uttara and Mirpur to the JU campus) through the same API the driver's phone uses, so you can show the live map on one laptop:

```bash
python simulate_bus.py                      # Uttara + Mirpur buses
python simulate_bus.py --buses uttara       # one bus
python simulate_bus.py --loop --step 80     # slower, repeats the route
```

Log in as a student, open **Live Map** and watch the buses move. Press `Ctrl+C` and they disappear from the map.

## API overview

| Method | Endpoint | Who |
|---|---|---|
| POST | `/api/auth/signup` | Public (creates a student account) |
| POST | `/api/auth/login` | Public |
| GET | `/api/me` | Logged in |
| GET | `/api/live/buses` | Logged in |
| GET | `/api/driver/me` | Driver |
| POST | `/api/driver/location` | Driver |
| POST | `/api/driver/stop` | Driver |
| POST | `/api/admin/drivers` | Admin |
| GET | `/api/schedule`, `/api/schedule/search?dest=` | Logged in |
| GET/POST | `/api/notifications`, `/api/admin/notifications` | Logged in / Admin |
| POST/GET | `/api/complaints`, `/api/complaints/my` | Logged in |

Interactive API docs: **http://127.0.0.1:8000/docs**

## Planned

- Push notifications when a bus is near your stop
- ETA to each stop based on route and speed
- Admin dashboard for managing drivers and routes
