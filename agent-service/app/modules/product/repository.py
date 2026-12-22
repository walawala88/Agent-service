from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.product.models import Product



class ProductRepository:

    def __init__(self, session:AsyncSession):
        self.session = session

    @staticmethod
    def _build_conditions(category: str | None = None):
        condition = [Product.status == "active"]
        if category:
            condition.append(Product.category == category)
        return condition

    async def query_by_category(self, category: str | None = None):

        result = await self.session.execute(
            select(Product)
            .where(*self._build_conditions(category))
            .order_by(Product.id.asc())
        )

        return result.scalars().all()

    async def count_products(self, category: str | None = None) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(Product)
            .where(*self._build_conditions(category))
        )
        return result.scalar_one()

    async def get_product_page(
        self, page: int, size: int, category: str | None = None
    ):
        result = await self.session.execute(
            select(Product)
            .where(*self._build_conditions(category))
            .order_by(Product.id.asc())
            .limit(size)
            .offset((page - 1) * size)
        )
        return result.scalars().all()

    async def find_candidates(
        self,
        categories: list[str],
        premium_min: Decimal | None,
        limit_per_category: int,
    ) -> list[Product]:
        # 每个险种查limit_per_category条，所以先定义list，收集结果
        candidate_products: list[Product] = []

        # 利用dict去重，并保留调用方传入的险种顺序，然后遍历逐个查询
        for category in dict.fromkeys(categories):
            conditions = [
                Product.status == "active",
                Product.category == category,
            ]
            if premium_min is not None:
                conditions.append(Product.min_premium < premium_min)

            products = await self.session.scalars(
                select(Product)
                .where(*conditions)
                .order_by(
                    Product.min_premium.asc().nullslast(),
                    Product.id.asc(),
                )
                .limit(limit_per_category)
            )
            candidate_products.extend(products.all())

        return candidate_products
