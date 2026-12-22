import math
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.product.models import Product
from app.modules.product.repository import ProductRepository


class ProductService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = ProductRepository(session)

    async def list_products(self, category: str | None = None) -> list[Product]:
        return await self.repository.query_by_category(category)


    async def get_product_page(
        self, page: int, size: int, category: str | None = None
    ) -> dict:
        total = await self.repository.count_products(category)
        items = await self.repository.get_product_page(page, size, category)
        return {
            "total": total,
            "page": page,
            "size": size,
            "pages": math.ceil(total / size) if total else 0,
            "items": items,
        }

    async def list_candidates(
            self,
            categories: list[str],
            premium_min: Decimal | None,
            limit_per_category: int,
    ) -> list[Product]:
        return await self.repository.find_candidates(
            categories=categories,
            premium_min=premium_min,
            limit_per_category=limit_per_category,
        )

