import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, make_asgi_app
from app.core.config import settings
from app.core.logging import setup_logging, logger
from app.api.v1.api import api_router

# Initialize structured logging
setup_logging()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Intelligent Crop & Climate Risk Platform for Vidarbha, Maharashtra",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS configuration
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Prometheus metrics setup
REQUEST_COUNT = Counter(
    "api_request_count", "Total count of API requests", ["method", "endpoint", "http_status"]
)
REQUEST_LATENCY = Histogram(
    "api_request_latency_seconds", "Request latency in seconds", ["endpoint"]
)

# Custom metrics tracking middleware
@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    start_time = time.time()
    
    # Process request
    response = await call_next(request)
    
    # Calculate response stats
    latency = time.time() - start_time
    method = request.method
    endpoint = request.url.path
    status_code = str(response.status_code)
    
    # Record metrics
    REQUEST_COUNT.labels(method=method, endpoint=endpoint, http_status=status_code).inc()
    REQUEST_LATENCY.labels(endpoint=endpoint).observe(latency)
    
    return response

# Mount Prometheus ASGI handler to expose /metrics
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# Include API Router
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/health", tags=["Health Monitoring"])
def health_check():
    """
    Health check endpoint returning system statuses.
    """
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "services": {
            "database": "online",
            "ml_pipelines": "loaded",
            "alerting_gateway": "simulated/online"
        }
    }
