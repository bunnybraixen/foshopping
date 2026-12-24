from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db import Db
from app.models import Member
from app.schemas import ClaimIn, LoginIn, MemberOut, PasswordChange, SetupIn, StatusOut
from app.security import (
    CurrentMember,
    OptionalMember,
    SessionToken,
    check_password,
    end_all_sessions,
    end_session,
    hash_password,
    start_session,
)

router = APIRouter(prefix="/api")

SETUP_LOCK = 7301


def is_setup_done(db: Session) -> bool:
    return bool(db.scalar(select(func.count()).select_from(Member)))


def get_member_for_update(db: Session, member_id: int) -> Member:
    member = db.scalar(
        select(Member)
        .where(Member.id == member_id, Member.is_active)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if member is None:
        raise HTTPException(404, "Esa persona ya no está en la lista.")
    return member


@router.get("/status")
def status(db: Db, me: OptionalMember) -> StatusOut:
    return StatusOut(
        setup_required=me is None and not is_setup_done(db),
        me=MemberOut.model_validate(me) if me else None,
    )


@router.post("/setup", status_code=201)
def setup(data: SetupIn, db: Db, response: Response) -> MemberOut:
    """Create the family. Works only once, while there are no members."""
    # Two phones finishing the wizard at the same time must not create two families.
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": SETUP_LOCK})
    if is_setup_done(db):
        raise HTTPException(409, "La familia ya fue configurada.")
    members = [
        Member(name=m.name, color=m.color, is_admin=i == data.admin_index)
        for i, m in enumerate(data.members)
    ]
    admin = members[data.admin_index]
    admin.password_hash = hash_password(data.admin_password)
    db.add_all(members)
    db.flush()
    start_session(db, response, admin)
    db.commit()
    return MemberOut.model_validate(admin)


@router.post("/auth/claim")
def claim(data: ClaimIn, db: Db, response: Response) -> MemberOut:
    """First sign-in: the member creates their own password."""
    member = get_member_for_update(db, data.member_id)
    if member.has_password:
        raise HTTPException(409, "Esta persona ya tiene contraseña.")
    member.password_hash = hash_password(data.password)
    start_session(db, response, member)
    db.commit()
    return MemberOut.model_validate(member)


@router.post("/auth/login")
def login(data: LoginIn, db: Db, response: Response) -> MemberOut:
    member = get_member_for_update(db, data.member_id)
    if not member.has_password:
        raise HTTPException(409, "Primero tienes que crear tu contraseña.")
    check_password(db, member, data.password)
    start_session(db, response, member)
    db.commit()
    return MemberOut.model_validate(member)


@router.post("/auth/logout", status_code=204)
def logout(db: Db, response: Response, token: SessionToken = None) -> None:
    end_session(db, response, token)
    db.commit()


@router.post("/auth/password", status_code=204)
def change_password(data: PasswordChange, db: Db, me: CurrentMember, response: Response) -> None:
    member = get_member_for_update(db, me.id)
    check_password(db, member, data.current_password)
    member.password_hash = hash_password(data.new_password)
    # Sign out every other device, then keep this one signed in.
    end_all_sessions(db, member.id)
    start_session(db, response, member)
    db.commit()
