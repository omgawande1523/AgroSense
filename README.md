# AgroSense AI: Intelligent Crop & Climate Risk Platform for Vidarbha

AgroSense AI is a state-of-the-art agricultural intelligence system developed to assess climate hazards, forecast rainfall, and predict crop yields across the 11 districts of the Vidarbha region in Maharashtra, India. Utilizing a daily climate dataset (1980–2024), the platform implements an ensemble modeling pipeline, Graph Neural Networks (GNN) for spatial risk diffusion, SHAP explainability overlays, and Bayesian-inspired confidence bands.

## Core Features
1. **Rainfall Forecasting**: 7-day, monthly, and seasonal forecasts using XGBoost, CatBoost, LightGBM, LSTM, and Transformer model ensembles.
2. **Crop Yield Prediction**: Expected production volumes (tonnes/hectare) for Cotton, Soybean, Rice, Pigeonpea, Chickpea, and Wheat.
3. **Drought & Flood Indexes**: Dynamic Drought Severity Index (DSI) and Flood Index tracking cumulative weather deviations.
4. **GNN Spatial Risk Diffusion**: Modeling contagion spillover hazards between contiguous districts via adjacency graph.
5. **AI Explainability**: Real-time SHAP waterfall charts illustrating contributing meteorological factors behind local yield reductions.
6. **Farmer Early Alerts**: Simulated Twilio SMS early warning broadcaster supporting English, Hindi, and Marathi languages.

---

## Technical Stack
- **Frontend**: React.js, TypeScript, TailwindCSS, Framer Motion, Recharts.
- **Backend**: FastAPI (Python 3.12), SQLAlchemy ORM, Pydantic, Uvicorn, structured loggers.
- **Database**: PostgreSQL with PostGIS extension.
- **ML / Data Science**: Scikit-Learn, XGBoost, Numpy, Pandas.
- **DevOps**: Docker, Docker Compose, Nginx, Prometheus monitoring, Grafana dashboards.

---

## Directory Structure
```
D:\AgroSenseAI
├── backend
│   ├── app
│   │   ├── api (v1 endpoints for weather, predictions, risk, crop-yield, XAI, alerts)
│   │   ├── core (config, security, database configuration, logging)
│   │   ├── models (SQLAlchemy db schemas)
│   │   ├── services (explain_service, alert_service, forecast_service)
│   │   └── ml (gnn, pipeline, models wrappers)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── seed.py (database schemas & climate datasets seeder)
├── frontend
│   ├── src
│   │   ├── components (Sidebar, DistrictMap SVG, charts overlays)
│   │   ├── pages (Dashboards for Executive/Farmer/Insurance/Gov/Admin/XAI)
│   │   └── App.tsx (state synchronizer)
│   ├── index.html
│   ├── package.json
│   └── Dockerfile
├── nginx (nginx.conf reverse proxy rules)
├── prometheus (prometheus.yml scraper configurations)
└── docker-compose.yml
```

---

## Quick Setup Instructions

### Prerequisites
- Docker & Docker Compose installed.

### 1. Build & Run Containerized Microservices
Execute in the root directory:
```bash
docker-compose up --build
```
This command spins up:
- PostgreSQL + PostGIS on port `5432`
- FastAPI backend on port `8000`
- React frontend served via Nginx on port `3000`
- Global Nginx reverse proxy on port `80`
- Prometheus on port `9090`
- Grafana on port `3001`

### 2. Seed Database Schemas & Climate Dataset
While the containers are running, run the database seeder from the backend container:
```bash
docker exec -it agrosense_backend python seed.py
```
This generates the PostgreSQL database schemas and populates the 44-year historical climate patterns for all 11 districts of Vidarbha, registering default stakeholder accounts.

---

## Default Stakeholder Logins
For development simulation, you can switch between these profiles in the sidebar:
- **Platform Admin**: `admin@agrosense.ai` / `admin123`
- **Agri-Researcher**: `researcher@agrosense.ai` / `researcher123`
- **Farmer (Ramesh)**: `farmer@agrosense.ai` / `farmer123`
- **Insurance Officer**: `insurance@agrosense.ai` / `insurance123`
- **Government Official**: `government@agrosense.ai` / `gov123`
