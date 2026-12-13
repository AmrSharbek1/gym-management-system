# Initial Team Ownership

| Owner | Apps / responsibility |
|---|---|
| Team Lead | accounts, core, repository setup, integration and review |
| Member 2 | trainees, subscriptions |
| Member 3 | trainers, training_programs |
| Shared / coordinated | payments and cross-domain registration / renewal workflows |

## Required coordination

1. Team Lead owns the custom user model and initial migration.
2. Each domain owner confirms model changes before migrations are created.
3. Payments is a shared integration point; assign one person to own its models and review changes before coding begins.
4. Trainee registration is a cross-domain atomic workflow. Agree on its orchestration owner and service interface.
5. Trainer deactivation and bulk reassignment are a cross-domain state transition. Coordinate its service and tests.
6. Training program creation must check current trainee/trainer assignment and active subscription state.

## Suggested implementation order

1. Repository and environment setup.
2. Custom User model and core infrastructure.
3. Trainer and trainee profile models.
4. Subscription and payment models.
5. Trainer assignment workflow.
6. Training program versioning.
7. API endpoints by contract.
8. Integration tests and contract review.
