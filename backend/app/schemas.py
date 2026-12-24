from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
Password = Annotated[str, Field(min_length=6, max_length=128)]
Color = Literal["rose", "orange", "amber", "green", "teal", "blue", "violet", "pink"]


class MemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str
    is_admin: bool
    has_password: bool


class StatusOut(BaseModel):
    setup_required: bool
    me: MemberOut | None


class MemberCreate(BaseModel):
    name: Name
    color: Color


class MemberUpdate(BaseModel):
    name: Name | None = None
    color: Color | None = None
    is_admin: bool | None = None


class SetupIn(BaseModel):
    members: Annotated[list[MemberCreate], Field(min_length=1, max_length=20)]
    admin_index: Annotated[int, Field(ge=0)]
    admin_password: Password

    @model_validator(mode="after")
    def check(self) -> "SetupIn":
        if self.admin_index >= len(self.members):
            raise ValueError("admin_index out of range")
        if len({m.name.lower() for m in self.members}) != len(self.members):
            raise ValueError("duplicated names")
        return self


class ClaimIn(BaseModel):
    member_id: int
    password: Password


class LoginIn(BaseModel):
    member_id: int
    password: Annotated[str, Field(max_length=128)]


class PasswordChange(BaseModel):
    current_password: Annotated[str, Field(max_length=128)]
    new_password: Password
