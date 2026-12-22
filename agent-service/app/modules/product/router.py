from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.product.schemas import PageResponse, ProductResponse
from app.modules.product.service import ProductService

router = APIRouter(prefix="/api/v1/products", tags=["products"])


def get_product_service(session: AsyncSession = Depends(get_session)):
    yield ProductService(session)


@router.get("", response_model=PageResponse)
async def list_products(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    size: int = Query(10, ge=1, le=100, description="每页条数，最大 100"),
    category: str | None = None,
    service: ProductService = Depends(get_product_service),
) -> PageResponse:
    # 2.分页查询并返回产品列表
    return await service.get_product_page(page, size, category)



@router.get(path="/candidates", response_model=list[ProductResponse])
async def list_candidates(
    categories: list[str] = Query(min_length=1),
    premium_min: Decimal | None = None,
    limit_per_category: int = 5,
    session: AsyncSession = Depends(get_session)
) -> list[ProductResponse]:
    # 1. 获取Service
    service = ProductService(session)
    # 2. 查询结果
    return await service.list_candidates(
        categories=categories,
        premium_min=premium_min,
        limit_per_category=limit_per_category,
    )
