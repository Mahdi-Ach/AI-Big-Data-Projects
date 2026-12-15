from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class LoginResponse(BaseModel):
    message: str = "Authentication successful"


class CurrentUserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    bank_id: str
