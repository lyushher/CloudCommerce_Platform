from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_user, require_admin

from app.api.routes import(health, inventory,
                            orders, products, root, users, auth)

api_router = APIRouter()

api_router.include_router(root.router)
api_router.include_router(health.router)
api_router.include_router(
    orders.router,
    dependencies=[Depends(get_current_user)],
)
api_router.include_router(
    inventory.router,
    dependencies=[Depends(require_admin)],
)
api_router.include_router(products.router)
api_router.include_router(users.router)
api_router.include_router(auth.router)