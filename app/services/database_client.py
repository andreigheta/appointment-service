from datetime import datetime

import httpx

from app.core.config import settings
from app.schemas.appointments import (
    AppointmentCreateRequest,
    AppointmentRead,
    AvailabilitySlotRead,
    PatientRead,
)


class DatabaseServiceError(Exception):
    pass


class DatabaseServiceValidationError(DatabaseServiceError):
    pass


class DatabaseServiceConflictError(DatabaseServiceError):
    pass


class DatabaseServiceClient:
    def __init__(self) -> None:
        self.base_url = settings.database_service_url.rstrip("/")
        self.timeout = settings.request_timeout_seconds

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json: dict | None = None,
    ) -> httpx.Response:
        url = f"{self.base_url}{path}"
        try:
            response = httpx.request(method=method, url=url, params=params, json=json, timeout=self.timeout)
        except httpx.HTTPError as exc:
            raise DatabaseServiceError("database-service is unreachable") from exc

        if response.status_code >= 500:
            raise DatabaseServiceError("database-service returned a server error")

        return response

    def readiness_check(self) -> None:
        response = self._request("GET", "/health/ready")
        self._raise_for_status(response)

    def _raise_for_status(self, response: httpx.Response) -> None:
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise DatabaseServiceError("database-service request failed") from exc

    def get_patient(self, patient_id: int) -> PatientRead | None:
        response = self._request("GET", f"/patients/{patient_id}")
        if response.status_code == 404:
            return None

        self._raise_for_status(response)
        return PatientRead.model_validate(response.json())

    def get_slot(self, slot_id: int) -> AvailabilitySlotRead | None:
        response = self._request("GET", f"/slots/{slot_id}")
        if response.status_code == 404:
            return None

        self._raise_for_status(response)
        return AvailabilitySlotRead.model_validate(response.json())

    def list_appointments(
        self,
        *,
        patient_id: int | None = None,
        slot_id: int | None = None,
        status: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AppointmentRead]:
        params: dict[str, str | int] = {
            "limit": limit,
            "offset": offset,
        }
        if patient_id is not None:
            params["patient_id"] = patient_id
        if slot_id is not None:
            params["slot_id"] = slot_id
        if status is not None:
            params["status"] = status
        if created_from is not None:
            params["created_from"] = created_from.isoformat()
        if created_to is not None:
            params["created_to"] = created_to.isoformat()

        response = self._request("GET", "/appointments", params=params)
        if response.status_code == 400:
            raise DatabaseServiceValidationError("invalid appointment filters")

        self._raise_for_status(response)
        return [AppointmentRead.model_validate(item) for item in response.json()]

    def get_appointment(self, appointment_id: int) -> AppointmentRead | None:
        response = self._request("GET", f"/appointments/{appointment_id}")
        if response.status_code == 404:
            return None

        self._raise_for_status(response)
        return AppointmentRead.model_validate(response.json())

    def create_appointment(self, payload: AppointmentCreateRequest) -> AppointmentRead:
        response = self._request("POST", "/appointments", json=payload.model_dump(mode="json"))
        if response.status_code == 409:
            raise DatabaseServiceConflictError("database-service rejected the appointment request")

        self._raise_for_status(response)
        return AppointmentRead.model_validate(response.json())

    def cancel_appointment(self, appointment_id: int) -> AppointmentRead | None:
        response = self._request("PATCH", f"/appointments/{appointment_id}/cancel")
        if response.status_code == 404:
            return None

        self._raise_for_status(response)
        return AppointmentRead.model_validate(response.json())

