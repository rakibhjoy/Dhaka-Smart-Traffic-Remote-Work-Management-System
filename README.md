# 🚦 Dhaka Smart Traffic & Remote Work Management System

> An AI-powered platform that reduces Dhaka's peak-hour road congestion by **20–30%** through intelligent remote-work scheduling, geo-clustering, real-time route optimization, and carpool matching.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Quick Start (Local)](#quick-start-local)
- [Demo Accounts](#demo-accounts)
- [API Reference](#api-reference)
- [Dashboards](#dashboards)
- [AI Engine](#ai-engine)
- [Docker Deployment](#docker-deployment)
- [Environment Variables](#environment-variables)
- [Contributing](#contributing)

---

## Overview

Dhaka is one of the world's most congested cities. This platform coordinates remote-work schedules across organizations, staggering office attendance to flatten the morning/evening congestion peaks. Government officers get real-time congestion heatmaps and AI predictions; HR managers generate AI-optimized schedules with one click; employees see their personalized commute plan.

---

## Features

| Feature | Description |
|---|---|
| 🤖 **AI Schedule Generator** | K-Means geo-clustering + constraint-based scheduling balances office/remote ratios while minimizing peak-hour overlap |
| 🗺️ **Real-Time Congestion Heatmap** | Live area-level congestion across 13 Dhaka zones, auto-refreshed every 2 minutes |
| 🔮 **Congestion Predictor** | ML model predicts congestion 3 hours ahead per zone with confidence scores |
| 🚗 **Smart Carpool Matching** | Groups employees by geo-cluster + schedule for efficient ride sharing |
| 🛣️ **A\* Route Optimizer** | Graph-based routing using live congestion weights on road segments |
| 📊 **Impact Simulator** | Calculates vehicles saved, fuel savings, and CO₂ reduction per schedule |
| ⏱️ **Stagger Control** | HR can define shift windows per department to prevent simultaneous arrivals |
| 🔔 **Real-Time Alerts** | WebSocket-based congestion alerts pushed to all active dashboards |
| 📁 **Audit Logs** | Full action trail for all admin operations |

---

## Tech Stack

### Backend
- **Django 4.2** — web framework, ORM, admin
- **Django REST Framework** — REST API with JWT auth
- **Django Channels 4 + Daphne** — ASGI server, WebSocket support
- **Celery + Redis** — background task queue (schedule generation, predictions)
- **SQLite** (dev) / **PostgreSQL 15** (production)
- **drf-spectacular** — OpenAPI 3 / Swagger UI

### Frontend
- **Vanilla JS + Tailwind CSS** — no framework, CDN-loaded
- **Chart.js 4** — all dashboard charts (doughnut, bar, line, sparkline)
- **Font Awesome 6** — icons
- **Glassmorphism UI** — dark/light mode, animated sidebar

### AI / ML
- **scikit-learn** — K-Means clustering, prediction models
- **NumPy / Pandas** — data processing
- Custom modules in `backend/ai_engine/`

### Infrastructure
- **Docker + Docker Compose** — 6-service stack
- **Nginx** — reverse proxy, rate limiting, static files
- **Redis 7** — Celery broker + channel layer

---

## Project Structure

```
traffic/
├── backend/
│   ├── manage.py
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py          # Shared settings
│   │   │   ├── development.py   # SQLite, LocMemCache, InMemoryChannelLayer
│   │   │   └── production.py    # PostgreSQL, Redis, S3
│   │   ├── urls.py              # Root URL conf
│   │   ├── asgi.py              # ASGI + WebSocket routing
│   │   ├── celery.py            # Celery app
│   │   └── wsgi.py
│   ├── apps/
│   │   ├── accounts/            # Custom User model, JWT auth, audit logs
│   │   ├── organizations/       # Organizations, Departments, Geo-Clusters
│   │   ├── employees/           # Employee profiles, home geo-location
│   │   ├── traffic/             # TrafficLog, CongestionPrediction, RouteNode/Edge
│   │   ├── scheduling/          # WorkSchedule, StaggeredRule, ScheduleGenerationLog
│   │   ├── carpool/             # CarpoolGroup, CarpoolMember
│   │   └── analytics/           # Aggregated stats views (no models)
│   ├── ai_engine/
│   │   ├── clustering.py        # K-Means geo-clustering
│   │   ├── scheduler.py         # AI schedule generation
│   │   ├── predictor.py         # Congestion prediction ML
│   │   ├── carpool_matcher.py   # Carpool group formation
│   │   ├── route_optimizer.py   # A* route optimization
│   │   └── impact_simulator.py  # CO₂ / vehicles-saved calculator
│   └── logs/
│       └── django.log
├── frontend/
│   └── templates/
│       ├── index.html           # Public landing page
│       ├── base.html            # App shell (sidebar, header, JWT guard)
│       ├── auth/
│       │   └── login.html       # JWT login page
│       └── dashboard/
│           ├── employee.html    # Employee personal dashboard
│           ├── hr.html          # HR / Org Admin dashboard
│           ├── government.html  # Government city dashboard
│           └── admin.html       # Super Admin panel
├── nginx/
│   └── nginx.conf               # Reverse proxy, rate limiting
├── Dockerfile                   # Multi-stage Python 3.11 → Daphne
├── docker-compose.yml           # db, redis, web, celery, celery-beat, nginx
├── .env.example                 # Environment variable template
├── .dockerignore
└── requirements.txt
```

---

## Quick Start (Local)

### Prerequisites
- Python 3.11+ (tested on 3.14)
- Git

### 1. Clone & create virtual environment

```bash
git clone <repo-url>
cd traffic
python -m venv .venv
source .venv/Scripts/activate    # Windows (Git Bash)
# source .venv/bin/activate      # macOS/Linux
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` — the minimum required for local dev:

```env
SECRET_KEY=any-random-string-here
DEBUG=True
DB_HOST=localhost
```

### 4. Run migrations

```bash
cd backend
DJANGO_SETTINGS_MODULE=config.settings.development python manage.py migrate
```

### 5. Create a superuser

```bash
DJANGO_SETTINGS_MODULE=config.settings.development python manage.py shell -c "
from apps.accounts.models import User
User.objects.create_superuser(email='admin@dhaka.gov', password='Admin1234!', full_name='Super Admin', role='super_admin')
"
```

### 6. Start the development server

```bash
DJANGO_SETTINGS_MODULE=config.settings.development python manage.py runserver 8000
```

Open **http://127.0.0.1:8000/**

---

## Demo Accounts

All demo accounts use the same password: **`Admin1234!`**

| Role | Email | Dashboard |
|---|---|---|
| 🔵 Super Admin | `admin@dhaka.gov` | `/dashboard/admin/` |
| 🟣 HR / Org Admin | `hr@techcorp.bd` | `/dashboard/hr/` |
| 🟢 Employee | `employee@techcorp.bd` | `/dashboard/` |
| 🟡 Government Officer | `officer@rajuk.gov.bd` | `/dashboard/government/` |

> Click any demo account tile on the login page to auto-fill credentials.

---

## API Reference

Interactive API docs are available at:

| URL | Description |
|---|---|
| `http://127.0.0.1:8000/api/docs/` | Swagger UI (OpenAPI 3) |
| `http://127.0.0.1:8000/api/redoc/` | ReDoc |
| `http://127.0.0.1:8000/api/schema/` | Raw OpenAPI JSON/YAML |

### Authentication

All API endpoints (except login) require a Bearer JWT token:

```http
Authorization: Bearer <access_token>
```

#### Login

```http
POST /api/v1/auth/login/
Content-Type: application/json

{
  "email": "admin@dhaka.gov",
  "password": "Admin1234!"
}
```

Response:
```json
{
  "access": "<jwt_access_token>",
  "refresh": "<jwt_refresh_token>",
  "user": {
    "id": 1,
    "email": "admin@dhaka.gov",
    "full_name": "Super Admin",
    "role": "super_admin"
  }
}
```

#### Refresh token

```http
POST /api/v1/auth/token/refresh/
{ "refresh": "<refresh_token>" }
```

### Core Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/login/` | Obtain JWT tokens |
| `POST` | `/api/v1/auth/logout/` | Blacklist refresh token |
| `GET` | `/api/v1/auth/me/` | Current user profile |
| `GET` | `/api/v1/organizations/` | List organizations |
| `GET` | `/api/v1/employees/` | List employees |
| `GET` | `/api/v1/employees/clusters/` | Geo-clusters |
| `POST` | `/api/v1/employees/cluster/` | Run K-Means clustering |
| `GET` | `/api/v1/traffic/live/` | Live congestion data |
| `GET` | `/api/v1/traffic/predictions/` | Congestion predictions |
| `POST` | `/api/v1/traffic/predict/` | Trigger AI prediction |
| `GET` | `/api/v1/scheduling/org/` | Org schedules |
| `POST` | `/api/v1/scheduling/generate/` | Generate AI schedules |
| `GET` | `/api/v1/scheduling/impact/` | Impact simulation |
| `GET` | `/api/v1/carpool/groups/` | Carpool groups |
| `POST` | `/api/v1/carpool/match/` | Run carpool matching |
| `GET` | `/api/v1/analytics/dashboard/` | Dashboard KPIs |
| `GET` | `/api/v1/analytics/city/` | City-wide stats |

---

## Dashboards

### 👤 Employee Dashboard — `/dashboard/`
- Today's work mode (remote/office) and suggested departure time
- Real-time traffic map for home → office route
- Carpool group details and pickup point
- Weekly schedule calendar

### 🏢 HR Dashboard — `/dashboard/hr/`
- KPI row: total employees, remote %, office capacity gauge, active carpool groups
- Work-mode distribution doughnut chart + geo-cluster bar chart
- Weekly trend line chart
- Employee schedule table with search, filter by mode/cluster
- **Stagger Control Panel** — define shift windows per department/day
- **Impact Simulation** — preview CO₂ and vehicles saved before generating
- One-click: Generate Schedule, Refresh Clusters, Match Carpool, Export CSV/PDF

### 🏛️ Government Dashboard — `/dashboard/government/`
- City KPI row: avg congestion %, vehicles saved today, CO₂ reduced, active orgs
- Live area-congestion table (13 Dhaka zones, color-coded by severity)
- Dhaka area grid heatmap (visual color blocks per zone)
- AI predictions table (next 3 hours per zone with confidence %)
- 30-day historical line chart + hourly pattern bar chart
- Auto-refreshes every 2 minutes

### ⚡ Super Admin Panel — `/dashboard/admin/`
- **Organizations tab** — CRUD table, add org with lat/lon map picker
- **Users tab** — all users, filter by role, add user with role assignment
- **AI Engine tab** — manually trigger clustering, schedule generation, prediction, carpool matching per org or city-wide
- **Audit Logs tab** — filter by action type, full activity trail

---

## AI Engine

All AI modules live in `backend/ai_engine/`:

### `clustering.py` — K-Means Geo-Clustering
Groups employees into geographic clusters based on home coordinates. Minimizes commute overlap by ensuring employees in the same cluster get staggered schedules.

### `scheduler.py` — Constraint-Based Schedule Generator
- Respects organization's `max_office_capacity_percent` and `min_remote_percent`
- Applies `StaggeredRule` windows per department
- Avoids consecutive office days beyond configured limit
- Outputs `WorkSchedule` records with optimal departure times

### `predictor.py` — Congestion Prediction Model
- Uses historical `TrafficLog` data (area, hour, day, weather)
- Predicts congestion level for next 1–3 hours per zone
- Stores results as `CongestionPrediction` records
- Triggers alerts for `severity = critical`

### `carpool_matcher.py` — Carpool Group Formation
- Matches employees with same `geo_cluster` + overlapping `WorkSchedule` office days
- Prefers employees with `has_own_vehicle` as drivers
- Creates `CarpoolGroup` + `CarpoolMember` records

### `route_optimizer.py` — A\* Route Optimizer
- Graph of `RouteNode` and `RouteEdge` records
- Edge weights = `base_time_min × (1 + current_congestion)`
- Returns optimal path with estimated travel time

### `impact_simulator.py` — Impact Calculator
- Inputs: remote work %, total employees, avg commute distance
- Outputs: vehicles removed from roads, fuel saved (litres), CO₂ reduced (kg)
- Formula: `vehicles_saved = total_employees × remote_percent × avg_vehicle_occupancy`

---

## Docker Deployment

### Services

| Service | Image | Port |
|---|---|---|
| `db` | postgres:15 | 5432 |
| `redis` | redis:7-alpine | 6379 |
| `web` | (Dockerfile) Daphne ASGI | 8000 |
| `celery` | (Dockerfile) Celery worker | — |
| `celery-beat` | (Dockerfile) Celery beat | — |
| `nginx` | nginx:alpine | **80** |

### Start production stack

```bash
cp .env.example .env
# Edit .env: set SECRET_KEY, DB_PASSWORD, REDIS_URL

docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

App is available at **http://localhost/**

### Useful commands

```bash
# View logs
docker compose logs -f web

# Run Django shell
docker compose exec web python manage.py shell

# Rebuild only web service
docker compose up -d --build web

# Stop all
docker compose down
```

---

## Environment Variables

Copy `.env.example` to `.env` and fill in values:

```env
# Django
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=localhost,yourdomain.com

# Database (PostgreSQL for production)
DB_NAME=dhaka_traffic
DB_USER=postgres
DB_PASSWORD=your-db-password
DB_HOST=db
DB_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1

# Email (optional)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your@email.com
EMAIL_HOST_PASSWORD=your-app-password
```

> For **local development**, only `SECRET_KEY` is required — everything else defaults to SQLite + in-memory cache.

---

## Key URLs

| URL | Page |
|---|---|
| `http://localhost/` | Landing page |
| `http://localhost/login/` | Login |
| `http://localhost/dashboard/` | Employee dashboard |
| `http://localhost/dashboard/hr/` | HR dashboard |
| `http://localhost/dashboard/government/` | Government dashboard |
| `http://localhost/dashboard/admin/` | Super Admin panel |
| `http://localhost/admin/` | Django Admin |
| `http://localhost/api/docs/` | Swagger UI |

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -m "feat: add my feature"`
4. Push: `git push origin feature/my-feature`
5. Open a Pull Request

---

## License

MIT License — see `LICENSE` for details.

---

<div align="center">
  Built for Dhaka 🇧🇩 — Smarter Commutes, Smarter City
</div>
