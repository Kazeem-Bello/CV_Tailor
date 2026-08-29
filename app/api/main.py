from fastapi import APIRouter

from app.api.v1.analysis_router import router as analysis_router
from app.api.v1.application_router import router as application_router
from app.api.v1.cover_letter_router import router as cover_letter_router
from app.api.v1.document_router import router as document_router
from app.api.v1.gap_router import router as gap_router
from app.api.v1.history_router import router as history_router
from app.api.v1.master_cv_router import router as master_cv_router
from app.api.v1.session_router import router as session_router
from app.api.v1.user_router import router as user_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(user_router, prefix="/user", tags=["User"])
api_router.include_router(session_router, prefix="/session", tags=["Session"])
api_router.include_router(master_cv_router, prefix="/master-cv", tags=["Master CV"])
api_router.include_router(application_router, prefix="/applications", tags=["Applications"])
api_router.include_router(analysis_router, prefix="/applications", tags=["Analysis"])
api_router.include_router(cover_letter_router, prefix="/applications", tags=["Cover letter"])
api_router.include_router(document_router, prefix="/applications", tags=["Documents"])
api_router.include_router(gap_router, tags=["Gaps"])
api_router.include_router(history_router, prefix="/history", tags=["History"])
