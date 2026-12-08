"""Root API module aggregating all feature module routers."""

from fastapi import APIRouter

from app.modules.bills.bill_module import router as bills_router

router = APIRouter(prefix="/api/v1")
for module_router in (bills_router,):
    router.include_router(module_router)
