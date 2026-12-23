# How we work

1. Start from an up-to-date `main`: `git switch main && git pull`
2. Create a short-lived branch: `feature/...`, `fix/...`, `docs/...` or `chore/...`
3. Make one logical change. Commit messages follow `type: what changed`, for example `fix: handle empty cart`. Types: `feat`, `fix`, `docs`, `test`, `chore`.
4. Push the branch and open a pull request. Fill in the template.
5. A teammate reviews and approves. Resolve every comment.
6. Squash and merge, then delete the branch.

Nobody pushes to `main` directly, including administrators.

## If you commit a secret

Deleting it in a new commit does not help: it stays in the history, and public repositories are scanned by attackers. **Revoke or change the secret first**, then tell your trainer, then clean the history.
