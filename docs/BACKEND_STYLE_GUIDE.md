# Backend Style Guide

## General rules

1. Follow PEP 8 and use clear, descriptive names.
2. Keep functions focused and small.
3. Avoid duplicate business logic.
4. Do not place business logic in serializers or APIViews.
5. Do not expose model instances or internal exceptions directly in responses.
6. Never commit secrets or personal data.

## Layer responsibilities

### APIViews (`views.py`)
- Handle HTTP-level concerns only.
- Check permissions through DRF permission classes.
- Validate input using serializers.
- Call selectors for reads and services for writes.
- Return the agreed API response format.
- Do not write complex ORM queries or multi-step workflows here.

### Serializers (`serializers.py`)
- Validate and normalize request data.
- Serialize response data.
- Keep cross-model workflows out of serializers.
- Avoid hidden database writes in `create()` or `update()` unless explicitly agreed.

### Selectors (`selectors.py`)
- Contain read-only queries.
- Use `select_related()` and `prefetch_related()` where appropriate.
- Apply access scoping in server-side querysets, not only in client filters.

### Services (`services.py`)
- Contain business operations and write workflows.
- Use `transaction.atomic()` for multi-record operations.
- Raise clear domain exceptions.
- Enforce business rules even if the caller bypasses the API layer.

### Models (`models.py`)
- Define fields, relationships, indexes, and database constraints.
- Keep model methods focused on behavior that naturally belongs to one model.
- Avoid placing API concerns in models.

## API conventions

- Use `APIView`, as agreed by the team.
- Version routes under `/api/v1/`.
- Keep endpoint paths and permissions aligned with `API_CONTRACT.md`.
- Do not invent endpoints or change request/response fields without updating and reviewing the contract.
- Use pagination for collection endpoints.
- Keep authentication mechanism pending until the contract decision is finalized.

## Imports and dependencies

- Prefer imports at module level.
- Avoid circular imports between domain apps.
- Use string model references for cross-app ForeignKeys.
- A domain app must not reach into another app's private helper functions; expose a service or selector with a clear interface.

## Tests

- Test success, validation errors, permission failures, and state conflicts.
- Test database constraints and atomic rollback for multi-model workflows.
- Name tests by behavior, not implementation detail.
