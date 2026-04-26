# SmileSchedule Appointment Service

`appointment-service` is the business-logic microservice for SmileSchedule. It sits in front of `database-service` and coordinates the appointment flow used by patients and administrators.

## Current scope

This implementation covers roughly half of the service:

- FastAPI application bootstrap
- HTTP integration with `database-service`
- patient lookup before booking
- slot availability checks before booking
- appointment creation and cancellation through the persistence service
- patient-oriented listing, filtered reads and summary endpoints
- appointment details endpoint and dependency readiness check
- container-ready local setup

## Environment

Copy `.env.example` to `.env` and adjust values if needed.

Important variable:

- `DATABASE_SERVICE_URL`: base URL of the existing `database-service`

## Run locally

```bash
docker compose up --build
```

Swagger UI will be available at `http://localhost:8100/docs`.

## Main endpoints

- `GET /health`
- `GET /health/ready`
- `GET /appointments` (supports `patient_id`, `slot_id`, `status`, `created_from`, `created_to`, `limit`, `offset`)
- `GET /appointments/{appointment_id}`
- `GET /appointments/patient/{patient_id}` (supports `status`, `limit`, `offset`)
- `GET /appointments/patient/{patient_id}/summary`
- `POST /appointments`
- `PATCH /appointments/{appointment_id}/cancel`

## Integration note

To book an appointment successfully, the target `database-service` must already expose:

- `GET /patients`
- `GET /patients/{id}`
- `GET /slots`
- `GET /slots/{id}`
- `GET /appointments`
- `GET /appointments/{id}`
- `POST /appointments`
- `PATCH /appointments/{id}/cancel`

