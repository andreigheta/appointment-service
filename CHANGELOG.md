# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog,
and this project adheres to Semantic Versioning.

## [Unreleased]

### Added

- Readiness endpoint at `/health/ready` to verify upstream database-service availability.
- Appointment details endpoint at `/appointments/{appointment_id}`.
- Filtered and paginated appointment listing support on `/appointments`.
- Filtered and paginated patient appointment listing support on `/appointments/patient/{patient_id}`.

### Changed

- Appointment listing flows now delegate filtering and pagination to `database-service` query parameters.
- Patient summary now aggregates appointments through paginated reads for better accuracy at higher volumes.

## [0.1.0]

### Added

- Initial `appointment-service` skeleton in a separate folder.
- FastAPI business-logic layer connected to the existing `database-service`.
- Appointment booking flow with patient and slot validation.
- Appointment cancellation flow delegated to `database-service`.
- Patient appointment listing and summary endpoints.
- Docker, environment template and project documentation for local execution.

