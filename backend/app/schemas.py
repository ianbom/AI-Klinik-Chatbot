import itertools
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from .core.config import WIB

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=140)
]
Info = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]
Clock = Annotated[str, Field(pattern=r"^(?:[01]\d|2[0-2]):[0-5]\d$|^23:00$")]
Status = Literal["confirmed", "completed", "cancelled", "no_show"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    login: Name
    password: str = Field(min_length=1, max_length=256)


class PatientInput(Input):
    name: Name
    nik: str = Field(pattern=r"^[0-9]{16}$")
    gender: Literal["Laki-laki", "Perempuan"]
    birth_date: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    address: Info

    @field_validator("birth_date")
    @classmethod
    def validate_date(cls, v):
        if date.fromisoformat(v) > datetime.now(WIB).date():
            raise ValueError("Tanggal lahir tidak valid")
        return v


class PatientEdit(PatientInput):
    version: int = Field(ge=1)


class DoctorInput(Input):
    name: Name
    specialty: Name
    profile: Info
    active: bool = True


class DoctorEdit(DoctorInput):
    version: int = Field(ge=1)


class SettingsInput(Input):
    name: Name
    info: Info
    greeting: Info
    enabled: bool | None = None


class ScheduleChange(Input):
    day: date | None = None
    weekday: int | None = Field(None, ge=1, le=7)
    slots: list[Clock] = Field(max_length=24)
    restore: bool = False
    version: int
    preview: bool = True
    affected: list[UUID] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_schedule(self):
        if (self.day is None) == (self.weekday is None) or (
            self.restore and not self.day
        ):
            raise ValueError("Pilih hari atau tanggal")
        if self.day and self.day < datetime.now(WIB).date():
            raise ValueError("Tanggal sudah lewat")
        self.slots.sort()
        mins = [int(t[:2]) * 60 + int(t[3:]) for t in self.slots]
        if any(b - a < 60 for a, b in itertools.pairwise(mins)):
            raise ValueError("Slot bertabrakan")
        return self


class Choice(Input):
    doctor: UUID
    day: date
    hour: Clock


class NewBooking(Choice):
    request_id: UUID
    patient: UUID | None = None
    new_patient: PatientInput | None = None
    phone: str = Field(pattern=r"^(?:\+?62|0)8[0-9]{7,12}$")

    @model_validator(mode="after")
    def one_patient(self):
        if (self.patient is None) == (self.new_patient is None):
            raise ValueError("Pilih satu pasien")
        return self


class StatusChange(Input):
    status: Literal["completed", "no_show", "cancelled"]
