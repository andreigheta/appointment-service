from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.appointments import (
    AppointmentCreateRequest,
    AppointmentCreateResponse,
    AppointmentRead,
    AppointmentStatus,
    PatientAppointmentSummary,
)
from app.services.database_client import (
    DatabaseServiceClient,
    DatabaseServiceConflictError,
    DatabaseServiceError,
    DatabaseServiceValidationError,
)

router = APIRouter()
db_client = DatabaseServiceClient()

PaginationLimit = Annotated[int, Query(ge=1, le=500)]
PaginationOffset = Annotated[int, Query(ge=0)]


@router.get("/health", tags=["health"])
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready", tags=["health"])
def readiness_check() -> dict[str, str]:
    try:
        db_client.readiness_check()
        return {"status": "ready", "database_service": "ok"}
    except DatabaseServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.get("/appointments", response_model=list[AppointmentRead], tags=["appointments"])
def list_appointments(
    patient_id: int | None = None,
    slot_id: int | None = None,
    status_filter: AppointmentStatus | None = Query(default=None, alias="status"),
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    limit: PaginationLimit = 100,
    offset: PaginationOffset = 0,
) -> list[AppointmentRead]:
    if created_from is not None and created_to is not None and created_to < created_from:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="created_to must be later than or equal to created_from",
        )

    try:
        return db_client.list_appointments(
            patient_id=patient_id,
            slot_id=slot_id,
            status=status_filter,
            created_from=created_from,
            created_to=created_to,
            limit=limit,
            offset=offset,
        )
    except DatabaseServiceValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except DatabaseServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.get("/appointments/{appointment_id}", response_model=AppointmentRead, tags=["appointments"])
def get_appointment(appointment_id: int) -> AppointmentRead:
    try:
        appointment = db_client.get_appointment(appointment_id)
        if appointment is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="appointment not found")

        return appointment
    except DatabaseServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.get("/appointments/patient/{patient_id}", response_model=list[AppointmentRead], tags=["appointments"])
def list_patient_appointments(
    patient_id: int,
    status_filter: AppointmentStatus | None = Query(default=None, alias="status"),
    limit: PaginationLimit = 100,
    offset: PaginationOffset = 0,
) -> list[AppointmentRead]:
    try:
        patient = db_client.get_patient(patient_id)
        if patient is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="patient not found")

        return db_client.list_appointments(
            patient_id=patient_id,
            status=status_filter,
            limit=limit,
            offset=offset,
        )
    except DatabaseServiceValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except DatabaseServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.get(
    "/appointments/patient/{patient_id}/summary",
    response_model=PatientAppointmentSummary,
    tags=["appointments"],
)
def get_patient_summary(patient_id: int) -> PatientAppointmentSummary:
    try:
        patient = db_client.get_patient(patient_id)
        if patient is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="patient not found")

        appointments: list[AppointmentRead] = []
        page_size = 500
        offset = 0

        # Pull all pages so summary counters remain accurate for patients with many appointments.
        while True:
            page = db_client.list_appointments(
                patient_id=patient_id,
                limit=page_size,
                offset=offset,
            )
            appointments.extend(page)

            if len(page) < page_size:
                break
            offset += page_size

        scheduled = [item for item in appointments if item.status == "scheduled"]
        cancelled = [item for item in appointments if item.status == "cancelled"]

        return PatientAppointmentSummary(
            patient_id=patient_id,
            total_appointments=len(appointments),
            scheduled_count=len(scheduled),
            cancelled_count=len(cancelled),
            active_appointments=scheduled,
        )
    except DatabaseServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post(
    "/appointments",
    response_model=AppointmentCreateResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["appointments"],
)
def create_appointment(payload: AppointmentCreateRequest) -> AppointmentCreateResponse:
    try:
        patient = db_client.get_patient(payload.patient_id)
        if patient is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="patient not found")

        slot = db_client.get_slot(payload.slot_id)
        if slot is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="slot not found")
        if slot.is_reserved:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="slot is already reserved")

        appointment = db_client.create_appointment(payload)
        return AppointmentCreateResponse(
            message="appointment created successfully",
            appointment=appointment,
        )
    except DatabaseServiceConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except DatabaseServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.patch(
    "/appointments/{appointment_id}/cancel",
    response_model=AppointmentCreateResponse,
    tags=["appointments"],
)
def cancel_appointment(appointment_id: int) -> AppointmentCreateResponse:
    try:
        appointment = db_client.cancel_appointment(appointment_id)
        if appointment is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="appointment not found")

        return AppointmentCreateResponse(
            message="appointment cancelled successfully",
            appointment=appointment,
        )
    except DatabaseServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

