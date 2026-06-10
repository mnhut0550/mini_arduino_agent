from dotenv import load_dotenv
from pathlib import Path

# Load .env from root (parent of backend folder)
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)
    print(f"✅ Loaded .env from: {env_path}")
else:
    load_dotenv()
    print("⚠️ Using .env from current directory")

import logging
import time
from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, PlainTextResponse, Response

from pydantic_settings import BaseSettings
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import pytz

from fastapi.responses import StreamingResponse

from backend.Server.router import user_router
from backend.Server.router import session_router
from backend.Server import sse_manager
from backend.Server.router import revision_router
from backend.Server.router import internal_router


import os
import psutil
from backend.Server.core.models import Base, engine

# ==========================
# Settings
# ==========================
class Settings(BaseSettings):
    APP_NAME: str = "Mini Arduino Agent Platform API"
    APP_VERSION: str = "0.0.0"
    DEBUG: bool = False
    CORS_ALLOW_CREDENTIALS: bool = False
    
    GZIP_MIN_SIZE: int = 1000

    # String fields - read directly from .env without JSON parsing
    CORS_ORIGINS: str = ""
    CORS_ALLOW_METHODS_STR: str = "*"
    CORS_ALLOW_HEADERS_STR: str = "*"
    TRUSTED_HOSTS_STR: str = "*"

    # Properties to convert strings to lists
    @property
    #// c o r s  o r i g i n s  l i s t
    def CORS_ORIGINS_LIST(self) -> List[str]:
        return [url.strip() for url in self.CORS_ORIGINS.split(',') if url.strip()]
    
    @property
    #// c o r s  a l l o w  m e t h o d s
    def CORS_ALLOW_METHODS(self) -> List[str]:
        return [m.strip() for m in self.CORS_ALLOW_METHODS_STR.split(',') if m.strip()]
    
    @property
    #// c o r s  a l l o w  h e a d e r s
    def CORS_ALLOW_HEADERS(self) -> List[str]:
        return [h.strip() for h in self.CORS_ALLOW_HEADERS_STR.split(',') if h.strip()]
    
    @property
    #// t r u s t e d  h o s t s
    def TRUSTED_HOSTS(self) -> List[str]:
        return [h.strip() for h in self.TRUSTED_HOSTS_STR.split(',') if h.strip()]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from .env that aren't defined

settings = Settings()

print(f"✅ Settings initialized: CORS_ORIGINS={settings.CORS_ORIGINS_LIST}")


# ==========================
# Logger
# ==========================
logger = logging.getLogger("myapp")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
handler.setFormatter(formatter)
logger.addHandler(handler)


# ==========================
# Scheduler
# ==========================
scheduler = AsyncIOScheduler(timezone=pytz.timezone("Asia/Ho_Chi_Minh"))


# ==========================
# Lifespan hook
# ==========================
    
@asynccontextmanager
#// Lifespan
async def lifespan(app: FastAPI):
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    # Tạo PostgreSQL enum types trước — dùng DO block để tránh lỗi duplicate khi restart
    from sqlalchemy import text
    with engine.connect() as conn:
        conn.execute(text("""
            DO $$ BEGIN
                CREATE TYPE build_status AS ENUM ('pending', 'success', 'failed');
            EXCEPTION WHEN duplicate_object THEN null;
            END $$;
        """))
        conn.execute(text("""
            DO $$ BEGIN
                CREATE TYPE artifact_type AS ENUM ('hex', 'bin', 'elf', 'map', 'lst');
            EXCEPTION WHEN duplicate_object THEN null;
            END $$;
        """))
        conn.commit()

    Base.metadata.create_all(engine, checkfirst=True)

    # Seed default admin account
    from backend.seed import seed
    seed()

    yield

    logger.info(f"🛑 Stopping {settings.APP_NAME}")


# ==========================
# FastAPI App
# ==========================
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    ## 📘 API Documentation - Mini Arduino Agent Platform

    Đây là nền tảng **Mini Arduino Agent** cho phép:
    
    - 🧑‍💻 **Auth & Users**: Đăng ký, đăng nhập, xác thực email, quản lý tài khoản.  
    - 📡 **Devices**: Đăng ký, lấy thông tin, cập nhật, xoá thiết bị.  
    - 💬 **Sessions & Messages**: Tạo phiên làm việc, gửi/nhận tin nhắn.  
    - 🔐 **Security**: Xác thực qua JWT (Access & Refresh Token).  
    
    ---
    ### 🔑 Authentication
    Tất cả các API (ngoại trừ `/auth/*`) yêu cầu **JWT Access Token**  
    > Header:  
    `Authorization: Bearer <access_token>`
    
    ---
    ### 📌 Response format
    ```json
    {
      "status_code": 200,
      "message": "Mô tả kết quả",
      "data": {... hoặc null}
    }
    ```
    """,
    contact={
        "name": "Mini Arduino Agent Support",
        "email": "ai.cbr.gen1@gmail.com",
    },
    debug=settings.DEBUG,
    lifespan=lifespan,
)


# ==========================
# Middleware
# ==========================
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.TRUSTED_HOSTS)
app.add_middleware(GZipMiddleware, minimum_size=settings.GZIP_MIN_SIZE)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS_LIST,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

@app.middleware("http")
#// Add Timing And Logging
async def add_timing_and_logging(request: Request, call_next):
    # Nếu endpoint là SSE → bỏ qua
    for sse_path in ["/messages_stream", "/messageNoti", "/notifications"]:
        if request.url.path.startswith(sse_path):
            return await call_next(request)

    start_ts = time.time()
    try:
        response = await call_next(request)

        if response is None:
            logger.error("call_next returned None for non-streaming request: %s %s",
                         request.method, request.url.path)
            return Response("Internal server error (no response)", status_code=500)

        return response

    except BaseException as exc:
        logger.exception("Unhandled exception in middleware while processing %s %s",
                         request.method, request.url.path)
        return Response("Internal server error", status_code=500)

    finally:
        duration = time.time() - start_ts
        logger.info("%s %s completed in %.3fs", request.method, request.url.path, duration)

# ==========================
# Exception handlers
# ==========================
@app.exception_handler(HTTPException)
#// Http Exception Handler
async def http_exception_handler(_, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status_code": exc.status_code,
            "message": exc.detail if isinstance(exc.detail, str) else "HTTP Error",
            "data": None,
        },
    )


@app.exception_handler(RequestValidationError)
#// Validation Exception Handler
async def validation_exception_handler(_, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"status_code": 422, "message": "Validation Error", "data": None},
    )


# ==========================
# Health check & root
# ==========================

@app.get("/__healthz", include_in_schema=False, tags=["Health"])
#// Health check endpoint for Docker healthcheck and monitoring
#// Returns 200 if healthy, 503 if unhealthy
async def healthz():
    try:
        health_status = {
            "status": "healthy",
            "checks": {}
        }
        
        # Check disk space for critical paths
        paths_to_check = {
            "firmware": os.getenv("FIRMWARE_PATH", "/app/firmware"),
            "data": os.getenv("DATA_PATH", "/app/data"),
            "logs": os.getenv("LOGS_PATH", "/app/logs"),
            "temp": os.getenv("TEMP_PATH", "/app/temp"),
        }
        
        for name, path in paths_to_check.items():
            try:
                if Path(path).exists():
                    usage = psutil.disk_usage(path)
                    health_status["checks"][f"disk_{name}"] = {
                        "status": "ok" if usage.percent < 90 else "warning",
                        "usage_percent": round(usage.percent, 2),
                        "free_gb": round(usage.free / (1024**3), 2)
                    }
                    
                    # Critical threshold: 95%
                    if usage.percent > 95:
                        health_status["status"] = "unhealthy"
                        return JSONResponse(
                            status_code=503,
                            content={
                                "status": "unhealthy",
                                "reason": f"Disk space critical for {name}: {usage.percent}%",
                                "checks": health_status["checks"]
                            }
                        )
            except Exception as e:
                health_status["checks"][f"disk_{name}"] = {
                    "status": "error",
                    "error": str(e)
                }
        
        # Check memory
        try:
            memory = psutil.virtual_memory()
            health_status["checks"]["memory"] = {
                "status": "ok" if memory.percent < 90 else "warning",
                "usage_percent": round(memory.percent, 2),
                "available_gb": round(memory.available / (1024**3), 2)
            }
            
            # Critical threshold: 95%
            if memory.percent > 95:
                health_status["status"] = "unhealthy"
                return JSONResponse(
                    status_code=503,
                    content={
                        "status": "unhealthy",
                        "reason": f"Memory critical: {memory.percent}%",
                        "checks": health_status["checks"]
                    }
                )
        except Exception as e:
            health_status["checks"]["memory"] = {
                "status": "error",
                "error": str(e)
            }
        
        # Check scheduler
        try:
            health_status["checks"]["scheduler"] = {
                "status": "ok" if scheduler.running else "stopped",
                "jobs_count": len(scheduler.get_jobs())
            }
        except Exception as e:
            health_status["checks"]["scheduler"] = {
                "status": "error",
                "error": str(e)
            }
        
        # All checks passed
        return PlainTextResponse("ok", status_code=200)
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )


@app.get("/health/detailed", include_in_schema=True, tags=["Health"])
#// Detailed health check with full metrics (for monitoring/debugging)
async def health_detailed():
    try:
        health_status = {
            "status": "healthy",
            "timestamp": time.time(),
            "checks": {}
        }
        
        # Disk checks
        paths_to_check = {
            "firmware": os.getenv("FIRMWARE_PATH", "/app/firmware"),
            "data": os.getenv("DATA_PATH", "/app/data"),
            "logs": os.getenv("LOGS_PATH", "/app/logs"),
            "temp": os.getenv("TEMP_PATH", "/app/temp"),
        }
        
        for name, path in paths_to_check.items():
            try:
                if Path(path).exists():
                    usage = psutil.disk_usage(path)
                    health_status["checks"][f"disk_{name}"] = {
                        "status": "ok" if usage.percent < 90 else "warning",
                        "total_gb": round(usage.total / (1024**3), 2),
                        "used_gb": round(usage.used / (1024**3), 2),
                        "free_gb": round(usage.free / (1024**3), 2),
                        "usage_percent": round(usage.percent, 2)
                    }
            except Exception as e:
                health_status["checks"][f"disk_{name}"] = {
                    "status": "error",
                    "error": str(e)
                }
        
        # Memory check
        try:
            memory = psutil.virtual_memory()
            health_status["checks"]["memory"] = {
                "status": "ok" if memory.percent < 90 else "warning",
                "total_gb": round(memory.total / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "used_gb": round(memory.used / (1024**3), 2),
                "usage_percent": round(memory.percent, 2)
            }
        except Exception as e:
            health_status["checks"]["memory"] = {
                "status": "error",
                "error": str(e)
            }
        
        # CPU check
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            health_status["checks"]["cpu"] = {
                "status": "ok" if cpu_percent < 90 else "warning",
                "usage_percent": round(cpu_percent, 2),
                "count": psutil.cpu_count()
            }
        except Exception as e:
            health_status["checks"]["cpu"] = {
                "status": "error",
                "error": str(e)
            }
        
        # Scheduler check
        try:
            health_status["checks"]["scheduler"] = {
                "status": "ok" if scheduler.running else "stopped",
                "running": scheduler.running,
                "jobs_count": len(scheduler.get_jobs()),
                "jobs": [
                    {
                        "id": job.id,
                        "name": job.name,
                        "next_run": str(job.next_run_time) if job.next_run_time else None
                    }
                    for job in scheduler.get_jobs()
                ]
            }
        except Exception as e:
            health_status["checks"]["scheduler"] = {
                "status": "error",
                "error": str(e)
            }
        
        return JSONResponse(content=health_status)
        
    except Exception as e:
        logger.error(f"Detailed health check failed: {str(e)}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )


# ── SSE endpoints ─────────────────────────────────────────────────────────────

#// Resolve JWT access token → user_id.
def _resolve_user_from_token(token: str) -> str | None:
    try:
        from backend.Server.utils.jwt_handler import verify_token
        payload = verify_token(token, "access")
        return payload.get("sub") if payload else None
    except Exception:
        return None


@app.get("/messages_stream", include_in_schema=False)
#// SSE — stream assistant replies.
async def messages_stream(token: str):
    user_id = _resolve_user_from_token(token)
    if not user_id:
        return JSONResponse({"detail": "Unauthorized"}, status_code=401)
    return StreamingResponse(
        sse_manager.stream_messages(user_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/messageNoti", include_in_schema=False)
#// SSE — stream step notifications.
async def message_noti(token: str):
    user_id = _resolve_user_from_token(token)
    if not user_id:
        return JSONResponse({"detail": "Unauthorized"}, status_code=401)
    return StreamingResponse(
        sse_manager.stream_notifications(user_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/health", include_in_schema=False)
#// Simple health check — used by Docker healthcheck
async def health():
    return PlainTextResponse("ok", status_code=200)


@app.get("/", include_in_schema=False)
#// Root
async def root():
    return JSONResponse({
        "status_code": 200,
        "message": f"Welcome to {settings.APP_NAME}",
        "data": {"version": settings.APP_VERSION},
    })


# ==========================
# Include routers
# ==========================
app.include_router(user_router.router)
app.include_router(session_router.router)
app.include_router(revision_router.router)
app.include_router(internal_router.router)