# Git Workflow

## Branches

- `main`: stable, reviewed code.
- `develop`: team integration branch.
- `feature/<app>-<task>`: feature branches.
- `fix/<app>-<issue>`: bug fixes.

## Daily workflow

```bash
git switch develop
git pull origin develop
git switch -c feature/trainees-list
```

Commit focused changes:

```bash
git add apps/trainees
git commit -m "feat(trainees): add trainee list API"
git push -u origin feature/trainees-list
```

Open a Pull Request from the feature branch into `develop`.

## Pull Request checklist

- [ ] Scope is focused and described.
- [ ] API contract is followed.
- [ ] Tests are added or updated.
- [ ] `python manage.py check` passes.
- [ ] Migrations are reviewed.
- [ ] No `.env`, credentials, database dumps, or unrelated files.
- [ ] No unrelated formatting or refactoring.

## Migration coordination

- Do not create migrations concurrently for the same app.
- Coordinate model changes before migration generation.
- Review migration dependencies across apps.
- Never edit an already shared migration to resolve a conflict; create a new migration instead.
- Run `python manage.py migrate` after pulling changes.

## Merge policy

- No direct commits to `main`.
- No direct commits to `develop` for feature work.
- At least one teammate reviews each Pull Request.
- Resolve review comments before merging.
