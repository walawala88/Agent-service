from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class InsurancePlanItemCreate(BaseModel):
    """方案中的单个推荐产品项"""

    product_id: int = Field(description="推荐保险产品的ID")
    recommendation_reason: str | None = Field(
        default=None,
        description="推荐该产品的理由",
    )
    annual_premium_budget: Decimal | None = Field(
        default=None,
        description="该产品年缴预算参考，单位：元",
    )


class InsurancePlanCreate(BaseModel):
    """保险推荐方案创建参数（用户确认后保存）"""

    plan_name: str = Field(description="方案名称，例如：家庭基础保障方案")
    summary: str | None = Field(default=None, description="方案整体说明")
    insured_profile: dict[str, Any] = Field(
        default_factory=dict,
        description="推荐时使用的被保险人画像，例如：年龄、职业、健康状况、预算等",
    )
    annual_premium_budget: Decimal | None = Field(
        default=None,
        description="方案组合的年缴预算参考，单位：元",
    )
    items: list[InsurancePlanItemCreate] = Field(
        min_length=1,
        description="方案包含的产品列表，按推荐优先级排序",
    )
