# Project Architecture

## Architectural style

The backend is organized by business domain. Each Django app owns its models, serializers, selectors, services, API views, URLs, and tests.

## Domain ownership

| App | Owns |
|---|---|
| accounts | User accounts and role identity |
| trainees | Trainee profile |
| trainers | Trainer profile and trainer assignment history |
| subscriptions | Subscription types and subscription records |
| payments | Payment records and payment correction history |
| training_programs | Training program versions, days, and exercises |
| core | Shared infrastructure and audit log |

## Request handling

- `views.py`: thin `APIView` classes; parse request, invoke serializer/service/selector, return response.
- `serializers.py`: request validation and response serialization.
- `selectors.py`: read-only ORM queries.
- `services.py`: writes and business workflows.
- `models.py`: persistence schema, relationships, and database constraints.
- `permissions.py`: domain-specific authorization, where required.
- `apis.py`: only reusable API helpers; not a dumping ground for endpoints.

## Cross-domain workflows

Some use cases span multiple apps. For example, trainee registration creates a user, trainee profile, trainer assignment, subscription, and payment. The workflow should be coordinated by one application service and run inside `transaction.atomic()`.

Agree on the service owner and function signature before parallel implementation. Avoid circular imports; import services locally inside orchestration functions when necessary.

## Data integrity

Use database constraints for invariants that can be expressed at database level. Validate role-specific rules and multi-model business processes in services. Do not rely on frontend validation.

## Model ownership

- `accounts.User` is the custom user model and must remain configured before the first migration.
- Manager and Employee are roles, not separate profile tables in the current analysis.
- Trainer and Trainee have one-to-one profile models.
- Do not delete historical assignments, subscriptions, payments, corrections, or training-program versions.
