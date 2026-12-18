
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=2,
        max_length=1000,
        description="Customer shopping query"
    )


class ProductSearchRequest(BaseModel):
    keyword: str = ""
    max_price: float | None = None


class CompareRequest(BaseModel):
    product_ids: list[int] = Field(
        min_length=2,
        max_length=4
    )
