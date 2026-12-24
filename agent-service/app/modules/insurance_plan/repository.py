from sqlalchemy.ext.asyncio import AsyncSession

from .models import InsurancePlan, InsurancePlanItem


class InsurancePlanRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_plan(self, plan: InsurancePlan) -> None:
        self.session.add(plan)

    async def add_items(self, items: list[InsurancePlanItem]) -> None:
        self.session.add_all(items)
