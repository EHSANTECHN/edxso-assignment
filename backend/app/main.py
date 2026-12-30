"""Local fictional studio: authenticated jobs, credit safety and operational metrics."""
import json, logging, os, time, uuid
from datetime import datetime, timezone
from pathlib import Path
import psycopg, redis
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import Counter, Histogram, CONTENT_TYPE_LATEST, generate_latest
from app.generation import router as generation_router
from app.auth import router as auth_router
from app.database import get_connection

class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({"time":datetime.now(timezone.utc).isoformat(),"level":record.levelname,"event":record.getMessage(),**getattr(record,"fields",{})})
handler=logging.StreamHandler();handler.setFormatter(JsonFormatter())
logger=logging.getLogger("edxso");logger.handlers=[handler];logger.setLevel(logging.INFO);logger.propagate=False
REQUESTS=Counter("edxso_http_requests_total","API HTTP requests",["method","route","status"])
LATENCY=Histogram("edxso_http_request_duration_seconds","API request latency",["route"],buckets=(.005,.01,.025,.05,.1,.25,.5,1,2,5,10))
app=FastAPI(title="EDXSO fictional studio demo",version="0.3.0")
app.include_router(generation_router);app.include_router(auth_router)
app.mount("/static",StaticFiles(directory=Path(__file__).parent/"static"),name="static")

@app.exception_handler(RequestValidationError)
async def validation_error(request, error):
    return JSONResponse({"detail":[{"loc":e["loc"],"msg":e["msg"],"type":e["type"]} for e in error.errors()]},status_code=422)

@app.middleware("http")
async def trace_request(request:Request,call_next):
    rid=str(uuid.uuid4());request.state.request_id=rid;started=time.perf_counter()
    try:response=await call_next(request)
    except Exception:
        logger.error("unhandled_request_error",extra={"fields":{"request_id":rid,"path":request.url.path}})
        response=JSONResponse({"detail":"Internal server error"},status_code=500)
    route=getattr(request.scope.get("route"),"path","unmatched");duration=time.perf_counter()-started
    if request.url.path!="/metrics":
        REQUESTS.labels(request.method,route,str(response.status_code)).inc();LATENCY.labels(route).observe(duration)
    response.headers.update({"X-Request-ID":rid,"X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY","Referrer-Policy":"no-referrer","Cache-Control":"no-store"})
    if request.url.path=="/":
        response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    logger.info("http_request",extra={"fields":{"request_id":rid,"method":request.method,"path":request.url.path,"status":response.status_code,"duration_ms":round(duration*1000,2)}})
    return response

@app.get("/",include_in_schema=False)
def home():return FileResponse(Path(__file__).with_name("index.html"))

@app.get("/config.js",include_in_schema=False)
def frontend_config():
    return Response("window.DEMO_API_BASE = "+json.dumps(os.environ.get("FRONTEND_API_BASE",""))+";",media_type="application/javascript")

@app.get("/metrics",include_in_schema=False)
def metrics():return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)

@app.get("/health",tags=["operations"])
def health():return {"status":"ok","service":"api","checkpoint":3}

@app.get("/health/ready",tags=["operations"])
def readiness():
    checks={"database":"down","redis":"down"}
    try:
        with get_connection() as connection:
            if connection.execute("SELECT 1 AS ok").fetchone()["ok"]==1:checks["database"]="up"
    except (psycopg.Error,OSError):logger.warning("dependency_unavailable",extra={"fields":{"dependency":"database"}})
    try:
        with redis.Redis.from_url(os.environ["REDIS_URL"],socket_connect_timeout=2,socket_timeout=2) as client:
            if client.ping():checks["redis"]="up"
    except redis.RedisError:logger.warning("dependency_unavailable",extra={"fields":{"dependency":"redis"}})
    ready=all(v=="up" for v in checks.values())
    return JSONResponse({"status":"ready" if ready else "not_ready","checks":checks},status_code=200 if ready else 503)
