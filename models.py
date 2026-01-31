# models.py
from typing import Optional
from sqlmodel import Field, SQLModel
from datetime import datetime
import uuid

class Organization(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    name: str
    tier: str = "free" # free, pro
    slug: str # unique url safe name
    created_at: datetime = Field(default_factory=datetime.utcnow)

class APIKey(SQLModel, table=True):
    key: str = Field(primary_key=True) # The actual secret key (sk_...)
    org_id: str = Field(foreign_key="organization.id", index=True)
    name: str # e.g. "Production Key"
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

# We define this Pydantic model for internal use (not a table)
class OrgContext(SQLModel):
    org_id: str
    tier: str
    rate_limit: int