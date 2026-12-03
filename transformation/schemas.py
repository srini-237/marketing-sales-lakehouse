from pydantic import BaseModel, Field


class UserRecord(BaseModel):
    user_id: int = Field(gt=0)
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    email: str = Field(min_length=3)
    age: int = Field(gt=0)  # Allows Under 18; quarantines age <= 0
    gender: str
    city: str
    state: str
    is_active_cohort: bool


class ProductRecord(BaseModel):
    product_id: int = Field(gt=0)
    title: str = Field(min_length=1)
    category: str
    brand: str
    price: float = Field(gt=0)
    discount_percentage: float = Field(ge=0, le=100)


class CartLineItemRecord(BaseModel):
    order_id: str = Field(min_length=1)
    user_id: int = Field(gt=0)
    transaction_date: str = Field(min_length=10)
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1)
    unit_price: float = Field(ge=0)
    discount_percentage: float = Field(ge=0, le=100)
