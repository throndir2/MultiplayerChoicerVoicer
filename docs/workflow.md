# Repository instructions

**Status:** Implemented
**Last Updated:** 2026-12-14
**Audience:** Contributors and coding agents
**Last verified:** 2026-12-14 against 1702fb3
**Code:** `AGENTS.md`, `.github/copilot-instructions.md`, `scripts/kb/check_task.py`, `package.json`, `scripts/deploy-rukkhadevata.ps1`, `scripts/configure-npm.ps1`, `scripts/kb/check_kb.py`, `Dockerfile`, `deploy/compose.yaml`

These instructions apply to all agent work in this repository.

## Task loop

Start with one agent and one loop. Use the [KB map](README.md) and follow the [KB search rules](kb.md#knowledge-base-first).
Keep a UTF-8 JSON file in the local session folder, outside Git. Set `$task` to its full path in PowerShell.
Do not store secrets or private data in the record.

1. Before edits, record the goal, inputs, output and constraints. Give each success criterion a unique name under `done_when`.
   Define its local check and expected result first. Include the required repository checks below.
2. Run `python scripts\kb\check_task.py --plan $task` from the repository root. Correct any missing fields before editing.
3. For a bug, reproduce the reported failure with a focused check before the fix (red).
   Record the failure. Change the smallest relevant part and repeat the same check (green).
   Never weaken a check, remove a criterion or skip a failure to get a pass.
4. Compare each expected result with the actual result. Record the command, inputs, revision, exit status and relevant output.
   Set `observed` to the evidence and `passed` to `true` only when the evidence proves the criterion.
   Save decisions, dead ends, attempt counts, risks and the next step after each attempt.
5. Stop on success. Otherwise retry only with new evidence or a changed approach.
   Stop at the second occurrence of the same failure, three attempts at the same problem, or the agreed budget, whichever comes first.
   Hand off the expected and observed results, missing evidence, remaining risks and next action. Do not publish incomplete work.
6. Before submission, run `python scripts\kb\check_task.py $task` without `--plan`.
   It returns a nonzero exit status for an invalid plan, missing observations or any verdict other than Boolean `true`.
   It checks the record, not the truth of the results. It never runs recorded commands or replaces local checks.

Example plan for one criterion:

```json
{
  "goal": "Keep the KB map accurate",
  "inputs": "Changed KB pages and their Code paths",
  "output": "Updated folder index",
  "constraints": "Local checks only",
  "done_when": {
    "index": {
      "check": "python scripts\\kb\\check_kb.py --diff origin/main",
      "expected": "Exit 0 and no missing index entries"
    }
  }
}
```

This example fails the final check until you add `observed` and `passed` inside `index`.
Keep earlier results in an `attempts` list when you retry.

### Ownership and resumption

Split work only at a real dependency boundary. Give each worker separate files or an isolated worktree.
Record the owner, inputs, dependencies, output and checks for each part.
Return the revision, changed paths, commands, expected and observed results, risks and next step to the owner.
The owner must collect all required evidence and check the combined result before submission.
For higher-risk work, such as a change to stored room data, require independent local review before publication.
Record the review result and resolve findings before proceeding.

On resume, read the record and compare it with the current files, revision and environment.
Reuse evidence only while the relevant inputs and checks remain unchanged. Repeat affected checks.
Obtain explicit approval before irreversible actions. Respect existing approval limits and user holds.
Record each external action and its identifier. Check the remote branch, pull request or deployed tag before repeating an action.
If the outcome is uncertain, stop and report the gap instead of repeating the action.

## Always merge finished work into `main` and deploy it

Do not leave finished work on a branch or in an open pull request. When a task is complete, merge it into `main`. Then deploy `main` to Rukkhadevata (see "Deploy every finished change" below).

1. Run the local checks from the repository root:

   ```powershell
   npm run typecheck
   npm test
   npm run build
   python scripts/kb/check_kb.py --diff origin/main
   ```

2. Fix every failure before you continue. Update the KB pages, Code paths, verification fields, and folder indexes for changed behavior.
3. Commit the changes to the session branch, and push the branch.
4. Open a pull request to `main`, or update the existing pull request for the branch.
5. Merge the pull request with a merge commit:

   ```powershell
   gh pr merge <number> --merge
   ```

   Do not add `--delete-branch` when you work in a Git worktree. The command then tries to check out `main`, which the main checkout already uses.

6. Make sure that the merge is complete: `gh pr view <number> --json state,mergedAt` must show `MERGED`. Directly after a push, GitHub can report "Pull Request is not mergeable" while it calculates the merge state. Wait until `gh pr view <number> --json mergeable,mergeStateStatus` shows `MERGEABLE` and `CLEAN`, then merge again.
7. If the pull request has a merge conflict, merge `origin/main` into the branch, resolve the conflict, run the checks again, push, and merge.
8. After a merge, a session branch can continue. Before new work, run `git fetch origin` and `git merge origin/main` on the branch.
9. If a new pull request cannot be opened for the branch (for example, the session's pull request is already merged), fast-forward `main` directly. First merge `origin/main` into the branch and run the checks. Then run `git push origin HEAD:main`. Never force-push `main`.
10. Deploy the new `main` to Rukkhadevata.

Stop before the merge only when the user asks for a draft, a review, or a hold.

## Deploy every finished change

After each merge into `main`, release `main` on Rukkhadevata. Do not ask for approval first.

1. Update the session branch to the merged `main`:

   ```powershell
   git fetch origin
   git merge --ff-only origin/main
   ```

   The script builds the image from the files in the worktree. Thus the worktree must contain exactly `origin/main`. `git status --short` must show nothing, and `git rev-parse HEAD` must equal `git rev-parse origin/main`.

2. Run the deploy script from the repository root:

   ```powershell
   pwsh -File scripts/deploy-rukkhadevata.ps1
   ```

   The script runs the type check and the tests, builds the image, copies it to Rukkhadevata, starts it and checks `/healthz`. It can take some minutes, so give the command a long wait time.

3. Check the public site. This command must show `200`:

   ```powershell
   curl.exe -s -o NUL -w "%{http_code}" https://choicervoicer.throndir.com/healthz
   ```

4. Run `git fetch origin` again. If `origin/main` moved while you deployed, another session merged work. Do steps 1 to 3 again, so that the newest `main` is live.
5. Tell the user the released image tag. The script prints it on the `Released` line.

If the deploy fails, find and fix the cause, merge the fix into `main`, and deploy again. Do not retry without a fix. If the live site is broken and you cannot fix it quickly, go back to the previous image with `-Rollback <tag>`. If the tag is wrong, the script lists the tags that are on Rukkhadevata.

Exceptions:

- Do not deploy when the merge changes only files that are not in the image.
  This includes `docs/`, `.github/`, root Markdown files, and `scripts/kb/`.
  The Dockerfile copies application sources and package manifests, not local KB tools.
  Tell the user that no deploy was necessary.
- Do not deploy when the user asks for a draft, a review, a hold, or no deploy.
- If Docker Desktop does not run or SSH to Rukkhadevata fails, report the deploy as blocked. Never report a deploy that did not complete as done.

## No remote CI

- Do not add GitHub Actions workflows or other hosted CI. Run all checks on the local computer.
- Before publication, inspect workflow triggers on the branch and `origin/main`. Stop if a push, pull request or merge would start hosted checks.
- The repository has no workflows, so a push or a merge uses no GitHub Actions minutes.

## Deployment

- The live site is `https://choicervoicer.throndir.com`. It runs on Rukkhadevata (`192.168.50.84`) on port `3090`, behind Cloudflare and Nginx Proxy Manager.
- To release `main`, run `pwsh -File scripts/deploy-rukkhadevata.ps1`. Do this after every merge (see "Deploy every finished change"). To go back to an earlier image, add `-Rollback <tag>`.
- `scripts/configure-npm.ps1` creates or updates the Nginx Proxy Manager host. It reads the login from `NPM_IDENTITY` and `NPM_SECRET` or from a prompt. Never write the login to a file, a commit or a log.
- See `docs/deployment.md` for the details.

## Project layout

- `packages/shared`: types, Zod schemas, socket event names, and the cue and caption logic.
- `apps/server`: the Fastify and Socket.IO server, the GameBanana catalog, pack processing and rooms.
- `apps/web`: the React and Vite client.
- `docs/README.md`: the current implementation map. Update the relevant KB page when behavior changes.
