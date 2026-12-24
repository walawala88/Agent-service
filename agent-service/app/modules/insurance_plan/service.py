from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.product.models import Product

from .models import InsurancePlan, InsurancePlanItem
from .repository import InsurancePlanRepository
from .schemas import InsurancePlanCreate


class InsurancePlanService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = InsurancePlanRepository(session)

    async def create_plan(self, user_id: int, data: InsurancePlanCreate) -> UUID:
        # 1.校验产品存在且不重复，避免外键错误和脏数据
        product_ids = [item.product_id for item in data.items]
        if len(set(product_ids)) != len(product_ids):
            raise ValueError("方案中包含重复的产品")

        existing = await self.session.scalars(
            select(Product.id).where(Product.id.in_(product_ids))
        )
        missing = set(product_ids) - set(existing.all())
        if missing:
            raise ValueError(f"以下产品不存在: {sorted(missing)}")

        # 2.创建方案主记录
        plan = InsurancePlan(
            user_id=user_id,
            plan_name=data.plan_name,
            summary=data.summary,
            insured_profile=data.insured_profile,
            annual_premium_budget=data.annual_premium_budget,
        )
        await self.repository.add_plan(plan)
        # flush 让数据库生成 plan.id，供方案项外键引用
        await self.session.flush()

        # 3.创建方案产品项，priority 按传入顺序递增
        items = [
            InsurancePlanItem(
                plan_id=plan.id,
                product_id=item.product_id,
                priority=index,
                recommendation_reason=item.recommendation_reason,
                annual_premium_budget=item.annual_premium_budget,
            )
            for index, item in enumerate(data.items, start=1)
        ]
        await self.repository.add_items(items)
        await self.session.flush()

        return plan.id
