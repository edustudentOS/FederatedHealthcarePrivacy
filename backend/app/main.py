from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_hospital_access, require_permission
from app.api.v1.audit_logs import router as audit_logs_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.auth import router as auth_router
from app.api.v1.hospitals import router as hospitals_router
from app.api.v1.roles import router as roles_router
from app.api.v1.research import router as research_router
from app.api.v1.users import router as users_router
from app.core.config import settings
from app.database import get_db
from app.models.user import User


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
)


@app.get("/")
def root():
    return {"message": "FederatedHealthcarePrivacy API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": settings.APP_NAME}


@app.get("/health/database")
def database_health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "connected", "database": "PostgreSQL"}
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )


@app.get("/api/v1/rbac-test")
def rbac_test(
    current_user=Depends(require_permission("analytics:read")),
):
    return {
        "message": "Permission granted",
        "user_id": str(current_user.id),
        "permission": "analytics:read",
    }


@app.get("/api/v1/hospitals/{hospital_id}/access-check")
def hospital_access_check(
    hospital_id: UUID,
    current_user: User = Depends(require_hospital_access),
):
    return {
        "message": "Hospital access granted",
        "requested_hospital_id": str(hospital_id),
        "user_hospital_id": str(current_user.hospital_id),
    }


app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(hospitals_router, prefix=settings.API_V1_PREFIX)
app.include_router(users_router, prefix=settings.API_V1_PREFIX)
app.include_router(roles_router, prefix=settings.API_V1_PREFIX)
app.include_router(research_router, prefix=settings.API_V1_PREFIX)
app.include_router(analytics_router, prefix=settings.API_V1_PREFIX)
app.include_router(audit_logs_router, prefix=settings.API_V1_PREFIX)
