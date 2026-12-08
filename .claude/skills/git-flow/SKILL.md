---
name: git-flow
description: Branch, commit and pull request flow for this repo. Use before creating a branch, committing, pushing, opening a PR or cleaning up after a merge.
---

# Git flow

Never commit or push to `main`. Changes reach `main` only through a pull request.

## 1. Branch
Start from an up-to-date `main`. Name the branch `phase<N>/<topic>`, for example `phase0/trino`.

```
git switch main
git pull --ff-only
git switch -c phase0/<topic>
```

## 2. Commit
- One logical change per commit.
- Run `make lint` and `make test` before every commit. Both must pass.
- Message: one short line saying what the commit does ("Add Trino service").
- No `Co-Authored-By` or other attribution lines.
- Never commit `.env` or any credential. New variables go in `.env.example`.

## 3. Push and open a PR
- Ask the owner before pushing.
- `git push -u origin <branch>`, then `gh pr create --base main`.
- PR description: what changed and how it was checked. Keep it short, with no attribution lines.

## 4. Merge
The owner merges, using "Rebase and merge", once the `lint` and `test` checks are green.
Claude never merges.

## 5. Clean up
After the merge:

```
git switch main
git pull --ff-only
git cherry main <branch>
git branch -D <branch>
git push origin --delete <branch>
```

`git cherry` must show only `-` lines (every commit is already on `main`) before you delete.
`-D` is needed because "Rebase and merge" gives the commits new ids.
