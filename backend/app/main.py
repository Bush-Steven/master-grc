
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles

from swagger_ui_bundle import swagger_ui_path

from app.config import settings
from app.database import check_database
from app.routers.risks import router as risks_router
from app.routers.organizations import router as organizations_router
from app.routers.audit import router as audit_router
from app.routers.compliance import router as compliance_router
from app.routers.audit_management import router as audit_management_router
from app.routers.policies import router as policies_router
from app.routers.dashboard import router as dashboard_router
from app.routers.notifications import router as notifications_router
from app.routers.copilot import router as copilot_router

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="SentinelGRC development API",
    docs_url=None,
    redoc_url=None,
)

# Swagger UI 4.15.5 compatibility
app.openapi_version = "3.0.3"


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Serve Swagger UI assets locally
app.mount(
    "/static",
    StaticFiles(directory=str(swagger_ui_path)),
    name="swagger-ui",
)

# Custom Swagger documentation using local assets
@app.get("/docs", include_in_schema=False)
def custom_swagger_ui():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
    )

# Register API routers
app.include_router(risks_router)
app.include_router(organizations_router)
app.include_router(audit_router)
app.include_router(compliance_router)
app.include_router(audit_management_router)
app.include_router(policies_router)
app.include_router(dashboard_router)
app.include_router(notifications_router)
app.include_router(copilot_router)


@app.get("/health", tags=["Operations"])
def health():
    return {
        "status": "ok",
        "service": "sentinelgrc-api",
        "environment": settings.app_env,
    }


@app.get("/health/database", tags=["Operations"])
def database_health():
    try:
        check_database()
        return {
            "status": "ok",
            "database": "connected",
        }
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        )


from app.routers.assessments import router as assessments_router
app.include_router(assessments_router)
