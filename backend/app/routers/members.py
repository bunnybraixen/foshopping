from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Db
from app.models import Member
from app.routers.auth import get_member_for_update
from app.schemas import MemberCreate, MemberOut, MemberUpdate
from app.security import AdminMember, end_all_sessions

router = APIRouter(prefix="/api/members")


def commit_unique_name(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Ya hay alguien con ese nombre.") from error


@router.get("")
def list_members(db: Db) -> list[MemberOut]:
    """Public: the sign-in screen shows the names."""
    members = db.scalars(select(Member).where(Member.is_active).order_by(Member.id))
    return [MemberOut.model_validate(m) for m in members]


@router.post("", status_code=201)
def add_member(data: MemberCreate, db: Db, admin: AdminMember) -> MemberOut:
    member = Member(name=data.name, color=data.color)
    db.add(member)
    commit_unique_name(db)
    return MemberOut.model_validate(member)


@router.patch("/{member_id}")
def update_member(member_id: int, data: MemberUpdate, db: Db, admin: AdminMember) -> MemberOut:
    member = get_member_for_update(db, member_id)
    if data.is_admin is not None and data.is_admin != member.is_admin:
        # Admins can never touch their own role, so there is always at least one.
        if member.id == admin.id:
            raise HTTPException(409, "No puedes quitarte a ti mismo como administrador.")
        # Otherwise anyone on the wifi could claim an administrator account.
        if data.is_admin and not member.has_password:
            raise HTTPException(409, "Esa persona primero tiene que entrar y crear su contraseña.")
        member.is_admin = data.is_admin
    if data.name is not None:
        member.name = data.name
    if data.color is not None:
        member.color = data.color
    commit_unique_name(db)
    return MemberOut.model_validate(member)


@router.post("/{member_id}/reset-password", status_code=204)
def reset_password(member_id: int, db: Db, admin: AdminMember) -> None:
    """Forget the password: the member creates a new one on their next sign-in."""
    member = get_member_for_update(db, member_id)
    if member.is_admin:
        raise HTTPException(409, "No se puede restablecer la contraseña de un administrador.")
    member.password_hash = None
    member.failed_attempts = 0
    member.locked_until = None
    end_all_sessions(db, member.id)
    db.commit()


@router.delete("/{member_id}", status_code=204)
def remove_member(member_id: int, db: Db, admin: AdminMember) -> None:
    member = get_member_for_update(db, member_id)
    if member.is_admin:
        raise HTTPException(409, "No se puede quitar a un administrador.")
    member.is_active = False
    member.password_hash = None
    end_all_sessions(db, member.id)
    db.commit()
