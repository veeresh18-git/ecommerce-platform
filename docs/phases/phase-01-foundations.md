# Phase 1: Foundations

Week 1, days 1-5. Runs on your laptop. Cost: $0.

## Business requirement

ShopCloud engineers edit files directly on the server. Nobody knows who changed what, and one person's laptop is the only place some scripts work. Management wants every change reviewed, traceable and reversible, and every engineer able to start work on day one.

## Real-world use case

This is your first week on a platform team: prepare your machine, find out why a server will not start, prove whether a fault is DNS, network, certificate or application, and get your first change approved.

## Tools and why we use them

- **Linux:** containers and most cloud servers run it, so production problems are solved on it.
- **Bash:** present on almost every server; good for joining commands together. Longer logic moves to Python later.
- **Git:** records who changed what and why, and lets you go back.
- **GitHub:** adds review and rules on top of Git. In Phase 4 it also runs the pipelines.
- **dig, nc, openssl, curl:** each tests one network layer, so you can find the layer that is broken.
- **pre-commit, gitleaks, ShellCheck:** catch secrets and script mistakes before they leave your laptop.

## Architecture

```
Your laptop (Ubuntu in WSL2, macOS or Linux)
  branch -> pre-commit checks -> commit -> push
                                            |
GitHub                                      v
  pull request -> teammate approves -> squash merge -> protected main

A request, layer by layer
  name -> DNS -> IP address -> TCP port -> TLS certificate -> HTTP status
```

## Prerequisites

- 16 GB RAM recommended, 20 GB free disk.
- Windows 11: run `wsl --install -d Ubuntu` in an administrator PowerShell and restart.
- macOS: use an Ubuntu virtual machine or GitHub Codespaces for the labs. They use Linux-only commands such as `ss` and `apt-get`.
- A personal GitHub account with two-factor sign-in.
- A partner. GitHub does not let you approve your own pull request.

On Windows, keep the repository inside Linux (`~/`), not under `/mnt/c`. File permissions do not work properly there, and it is slower.

## Repository structure for this phase

```
ecommerce-platform/
  .editorconfig  .gitattributes  .gitignore
  .pre-commit-config.yaml
  .github/
    pull_request_template.md
    branch-protection.json
  automation/bash/
    check-workstation.sh        given: reports what is missing
    net-check.sh                you write this on Day 3
    setup-workstation.sh        you write this on Day 5
    tests/run-tests.sh          tells you when you are finished
  docs/
    phases/  labs/  handouts/  quizzes/  interview/
    labs/phase-01-files/        broken server and conflict generators
```

## Hands-on tasks and commands

All tasks, commands and expected results are in the [lab guide](../labs/phase-01-labs.md):

1. Day 1: prepare the machine, create both repositories.
2. Day 2: repair a server that will not start.
3. Day 3: write `net-check.sh`.
4. Day 4: branches, a merge conflict, undoing mistakes.
5. Day 5: pre-commit, protected `main`, write `setup-workstation.sh`, merge through review.

## Configuration files explained

**`.gitattributes`**: `* text=auto eol=lf` stores and checks out text with Linux line endings. Without it, a script saved on Windows fails with `bash\r: No such file or directory`.

**`.gitignore`**: keeps secrets and generated files out. `!.env.example` is an exception, so we can share the names of settings without their values. It does not affect files Git already tracks.

**`.pre-commit-config.yaml`**: each `rev` is a full commit SHA. A tag can be moved to different code; a SHA cannot. `no-commit-to-branch` blocks commits on `main` before you even push.

**`branch-protection.json`**

- `enforce_admins: true`: the rules apply to repository owners too.
- `required_approving_review_count: 1`: one other person must approve.
- `dismiss_stale_reviews: true`: a new push cancels an old approval, so nobody can add code after the review.
- `required_linear_history: true`: only squash or rebase merges, which keeps history easy to read.
- `required_status_checks: null`: no pipeline exists yet. Phase 4 fills this in.

## Code explained: `check-workstation.sh`

```bash
set -euo pipefail
```
`-e` stops on an unhandled error, `-u` stops on an unset variable, `pipefail` makes a pipeline fail if any part fails. Without these, Bash carries on after errors.

```bash
fail() { printf '[FAIL] %s\n' "$1"; failures=$((failures + 1)); }
```
We count failures instead of exiting, so one run shows every problem. We avoid `((failures++))`: it returns an error code when the old value is 0, and `set -e` would end the script.

```bash
if command -v "$tool" >/dev/null 2>&1; then
```
`command -v` asks whether the shell can find a program. `>/dev/null 2>&1` hides normal output and errors, because we only need the exit code.

```bash
free_gb="$(df -Pk "$HOME" | awk 'NR == 2 { print int($4 / 1024 / 1024) }')"
```
`df -Pk` prints free space in kilobytes, always one line per disk. `NR == 2` skips the header, `$4` is the free column, and dividing twice by 1024 gives gigabytes.

```bash
main "$@"
```
`"$@"` passes on all arguments and keeps ones with spaces intact. The quotes matter.

## Code explained: `shop_stub.py`

- `ThreadingHTTPServer(("127.0.0.1", port), ...)`: only your own machine can connect. `0.0.0.0` would accept connections from the network, which matters in Phase 3.
- `/health`: tells a load balancer or Kubernetes whether to send traffic. `--unhealthy` makes it answer 503.
- `json.dumps(record)`: one JSON object per line. Machines can search it easily, which Loki uses in Phase 10.
- `flush=True`: writes each line at once. Otherwise the last lines can be lost when a process is killed.

## Expected output

After Day 1:
```
[PASS] git is installed
...
Ready for Phase 1.
```
After Day 5:
```
$ automation/bash/tests/run-tests.sh
...
12 passed, 0 failed
```

## Validation

```bash
automation/bash/check-workstation.sh
automation/bash/tests/run-tests.sh
SKIP=no-commit-to-branch .venv/bin/pre-commit run --all-files
git push origin main          # after a test commit: must be rejected
gh pr list --state merged     # must show your pull request
```

## Common errors

- **`bash\r: No such file or directory`**: the file has Windows line endings. Run `sed -i 's/\r$//' FILE` and check that `.gitattributes` exists.
- **`Permission denied` running a script**: it is not executable (`chmod u+x FILE`), or it sits under `/mnt/c`.
- **`Address already in use`**: another process has the port. Find it with `ss -ltnp | grep PORT`.
- **`Permission denied (publickey)` on push**: GitHub does not know your key. Run `gh auth login` again and choose HTTPS.
- **`fatal: refusing to merge unrelated histories`**: you created the repository twice. Clone it again and copy your work in.
- **`ensurepip is not available`**: run `sudo apt-get install -y python3-venv`.
- **Browser works, but WSL cannot connect**: often a VPN, proxy or company firewall. Compare `nc -zv github.com 443` in WSL with `Test-NetConnection github.com -Port 443` in PowerShell. Use a home network or Codespaces.
- **Branch protection returns 403 or 404**: the repository is private on a free plan, or you are not its administrator.

## Interview questions

See [Phase 1 interview questions](../interview/phase-01-interview.md).

## Assignment

Due before Day 6. Submit one pull request in your own repository.

1. Add `automation/bash/log-report.sh FILE`. It prints, for each URL path, the number of requests and the error percentage. Status 500 and above counts as an error.
2. It must exit with code 64 when called wrongly and 1 when the file cannot be read.
3. Add at least three tests to `run-tests.sh`: good file, missing file, no argument.
4. In the pull request, explain in five sentences or fewer how you would tell a DNS problem from a firewall problem.

Marking (20 points): correct result 8, errors handled 4, tests 4, clear pull request 4.

## Trainer demonstration checklist

- [ ] Show `check-workstation.sh` failing, then passing
- [ ] Trace one request with `dig`, `nc`, `openssl`, `curl`
- [ ] Break and repair a permission live
- [ ] Create and resolve a conflict on screen
- [ ] Show gitleaks blocking a fake secret
- [ ] Show a direct push to `main` being rejected
- [ ] Review a student pull request aloud

## Definition of Done

- [ ] `check-workstation.sh` ends with "Ready for Phase 1"
- [ ] All 12 tests pass
- [ ] Both repositories exist on GitHub, and `main` is protected
- [ ] A direct push to `main` is rejected
- [ ] One pull request was approved by someone else and merged
- [ ] You can explain all four Day 2 faults without notes
- [ ] Quiz score of 8 out of 10 or more
