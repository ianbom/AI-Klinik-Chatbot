from datetime import date, datetime, time
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    id: Mapped[UUID] = mapped_column(
        primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )


class Doctor(Base):
    __tablename__ = "doctor"
    specialty: Mapped[str] = mapped_column(index=True)
    name: Mapped[str]
    profile: Mapped[str]
    active: Mapped[bool] = mapped_column(server_default="true")
    version: Mapped[int] = mapped_column(server_default="1")


class Weekly(Base):
    __tablename__ = "weekly_slot"
    doctor_id: Mapped[UUID] = mapped_column(ForeignKey("doctor.id"))
    weekday: Mapped[int]
    start_time: Mapped[time]
    __table_args__ = (
        UniqueConstraint("doctor_id", "weekday", "start_time"),
        CheckConstraint("weekday between 1 and 7"),
    )


class ExceptionDay(Base):
    __tablename__ = "exception_day"
    doctor_id: Mapped[UUID] = mapped_column(ForeignKey("doctor.id"))
    day: Mapped[date]
    closed: Mapped[bool]
    __table_args__ = (UniqueConstraint("doctor_id", "day"),)


class Special(Base):
    __tablename__ = "special_slot"
    exception_day_id: Mapped[UUID] = mapped_column(
        ForeignKey("exception_day.id", ondelete="CASCADE")
    )
    start_time: Mapped[time]
    __table_args__ = (UniqueConstraint("exception_day_id", "start_time"),)


class Slot(Base):
    __tablename__ = "slot"
    doctor_id: Mapped[UUID] = mapped_column(ForeignKey("doctor.id"))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    __table_args__ = (UniqueConstraint("doctor_id", "starts_at"),)


class Patient(Base):
    __tablename__ = "patient"
    nik: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    gender: Mapped[str]
    birth_date: Mapped[str]
    address: Mapped[str]
    version: Mapped[int] = mapped_column(server_default="1")
    __table_args__ = (
        CheckConstraint("nik ~ '^[0-9]{16}$'"),
        CheckConstraint("birth_date ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'"),
    )


class Conversation(Base):
    __tablename__ = "conversation"
    phone: Mapped[str] = mapped_column(unique=True)


class Draft(Base):
    __tablename__ = "draft"
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversation.id"), index=True
    )
    slot_id: Mapped[UUID | None] = mapped_column(ForeignKey("slot.id"), index=True)
    payload_cipher: Mapped[bytes]
    step: Mapped[str]
    revision: Mapped[int] = mapped_column(server_default="1")
    approved_revision: Mapped[int | None]
    __table_args__ = (
        Index(
            "active_draft",
            "conversation_id",
            unique=True,
            postgresql_where=text("step NOT IN ('confirmed','cancelled')"),
        ),
    )


class Inbox(Base):
    __tablename__ = "inbox"
    media_type: Mapped[str | None]
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversation.id"), index=True
    )
    event_key: Mapped[str] = mapped_column(unique=True)
    payload_cipher: Mapped[bytes]
    state: Mapped[str] = mapped_column(server_default="pending", index=True)
    attempts: Mapped[int] = mapped_column(server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )


class Booking(Base):
    __tablename__ = "booking"
    draft_id: Mapped[UUID] = mapped_column(ForeignKey("draft.id"), unique=True)
    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patient.id"), index=True)
    slot_id: Mapped[UUID] = mapped_column(ForeignKey("slot.id"), index=True)
    code: Mapped[str] = mapped_column(unique=True)
    status: Mapped[str] = mapped_column(server_default="confirmed")
    affected: Mapped[bool] = mapped_column(server_default="false")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    __table_args__ = (
        CheckConstraint("status in ('confirmed','completed','cancelled','no_show')"),
        Index(
            "booking_confirmed_slot",
            "slot_id",
            unique=True,
            postgresql_where=text("status = 'confirmed'"),
        ),
    )


class Message(Base):
    __tablename__ = "message"
    conversation_id: Mapped[UUID] = mapped_column(ForeignKey("conversation.id"))
    event_key: Mapped[str] = mapped_column(unique=True)
    direction: Mapped[str]
    text: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    __table_args__ = (Index("ix_messages_by_time", "conversation_id", "created_at"),)


class Delivery(Base):
    __tablename__ = "delivery"
    booking_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("booking.id"), index=True
    )
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversation.id"), index=True
    )
    event_key: Mapped[str] = mapped_column(unique=True)
    payload_cipher: Mapped[bytes]
    state: Mapped[str] = mapped_column(server_default="pending", index=True)
    attempts: Mapped[int] = mapped_column(server_default="0")
    provider_ref: Mapped[str | None]
    ready_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
    failure: Mapped[str | None]
    __table_args__ = (Index("ix_delivery_provider_ref", "provider_ref", unique=True),)


class Admin(Base):
    __tablename__ = "admin"
    login: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]


class Session(Base):
    __tablename__ = "session"
    admin_id: Mapped[UUID] = mapped_column(ForeignKey("admin.id"), index=True)
    token_hash: Mapped[bytes] = mapped_column(unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Audit(Base):
    __tablename__ = "audit"
    admin_id: Mapped[UUID] = mapped_column(ForeignKey("admin.id"), index=True)
    action: Mapped[str]
    target: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class Settings(Base):
    __tablename__ = "settings"
    clinic_name: Mapped[str]
    public_info: Mapped[str]
    greeting: Mapped[str]
    chatbot_enabled: Mapped[bool] = mapped_column(server_default="false")
    worker_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    device_connected: Mapped[bool] = mapped_column(server_default="false")
