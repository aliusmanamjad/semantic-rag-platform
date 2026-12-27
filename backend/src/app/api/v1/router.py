from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import assert_same_origin
from app.api.v1.admin import router as admin_router
from app.api.v1.api_clients import router as api_clients_router
from app.api.v1.auth import router as auth_router
from app.api.v1.conversations import router as conversations_router
from app.api.v1.documents import router as documents_router
from app.api.v1.duplicates import router as duplicates_router
from app.api.v1.feedback import router as feedback_router
from app.api.v1.knowledge_bases import router as knowledge_bases_router
from app.api.v1.llm import router as llm_router
from app.api.v1.public import router as public_router
from app.api.v1.rag_chat import router as rag_chat_router
from app.api.v1.uat import router as uat_router

router = APIRouter(prefix="/api/v1", dependencies=[Depends(assert_same_origin)])
router.include_router(auth_router)
router.include_router(knowledge_bases_router)
router.include_router(documents_router)
router.include_router(duplicates_router)
router.include_router(admin_router)
router.include_router(llm_router)
router.include_router(conversations_router)
router.include_router(rag_chat_router)
router.include_router(public_router)
router.include_router(feedback_router)
router.include_router(api_clients_router)
router.include_router(uat_router)
