from dataclasses import dataclass
from typing import Optional


@dataclass
class UserRecord:
    id: int
    email: str
    username: str
    phone: str
    country: Optional[str]
    password_hash: str
    created_at: str
