from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, EmailStr, Field

from app.models.saas import PlanTier, UserRole


class RegisterRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=200)
    tax_id: Optional[str] = Field(default=None, max_length=40)
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int


class OrganizationOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    tax_id: Optional[str]
    country_code: str

    model_config = {"from_attributes": True}


class SubscriptionOut(BaseModel):
    plan_tier: PlanTier
    status: str
    monthly_query_limit: int
    queries_used_this_month: int
    max_users: int
    max_watchlists: int
    api_access_enabled: bool

    model_config = {"from_attributes": True}


class UserProfileOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    last_login_at: Optional[datetime]
    organization: OrganizationOut
    subscription: Optional[SubscriptionOut]

    model_config = {"from_attributes": True}
