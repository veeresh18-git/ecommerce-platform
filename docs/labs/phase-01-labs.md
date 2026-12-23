# Phase 1 labs

Type the commands instead of pasting them. When stuck, spend 10 minutes investigating, then use the hint, then ask.

## Day 1: your workstation and repositories

**Goal:** a working machine and two repositories.

1. Install the tools in Ubuntu:
   ```bash
   sudo apt-get update
   sudo apt-get install -y bind9-dnsutils ca-certificates curl git iproute2 jq lsof \
     netcat-openbsd openssl python3 python3-venv shellcheck tree wget
   ```
2. Install the GitHub CLI from GitHub's own package source. Follow the Debian and Ubuntu section of <https://github.com/cli/cli/blob/trunk/docs/install_linux.md>. The version in Ubuntu's own source is older.
3. Tell Git who you are. This address becomes public, so use the private one GitHub gives you under *Settings > Emails*:
   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "ID+USERNAME@users.noreply.github.com"
   git config --global init.defaultBranch main
   ```
4. Sign in with `gh auth login`. Choose GitHub.com, HTTPS and the browser.
5. Create your copies. Your trainer gives you `TRAINER`:
   ```bash
   mkdir -p ~/shopcloud && cd ~/shopcloud
   gh repo create ecommerce-platform --public --template TRAINER/ecommerce-platform --clone
   gh repo create ecommerce-gitops --public --template TRAINER/ecommerce-gitops --clone
   cd ecommerce-platform
   automation/bash/check-workstation.sh
   ```

**Expected:** `Ready for Phase 1.`

**Think:** why does the project use two repositories? Write down your guess. We return to it in Phase 7.

## Day 2: the server that will not start

**Story:** a colleague changed something and left. The shop will not start. There are **three** faults that stop it, plus **one** security problem.

```bash
cp -r docs/labs/phase-01-files ~/lab-files
~/lab-files/day2-lab.sh start
cd ~/shopcloud-lab
./start-shop.sh
```

Fix one fault at a time. Before each fix, write down the exact error and what you think it means.

Useful commands: `ls -l`, `chmod`, `cat`, `ss -ltnp`, `lsof -i :PORT`, `ps -fp PID`, `kill PID`.

Rules: no `sudo`, no `chmod 777`, and do not change the port.

<details><summary>Hint 1</summary>

Look at the first column of `ls -l start-shop.sh`. Which letter is missing?
</details>
<details><summary>Hint 2</summary>

The error names a file. Who is allowed to read it?
</details>
<details><summary>Hint 3</summary>

Something else owns the port. Find its PID, check what it is, and only then stop it.
</details>

**Expected:** in a second terminal, `curl localhost:8081/health` prints `{"status": "ok", "service": "shop-stub"}`.

**Security problem:** one file in `config/` can be changed by anybody. Find it and set safe permissions.

**Log questions**, using `logs/access.log` and only `grep`, `awk`, `sort` and `uniq`:

1. How many requests failed with status 500?
2. Which path has all the failures?
3. What percentage of requests to that path fail?

**Clean up:** stop the shop with Ctrl+C, then run `~/lab-files/day2-lab.sh reset`.

## Day 3: one request, four layers

**Part A: look at each layer by hand.** Write down one fact from each command.

```bash
dig +short github.com                          # DNS: name to address
nc -zv -w 5 github.com 443                     # TCP: is the port open?
openssl s_client -connect github.com:443 -servername github.com </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -enddate    # TLS: whose certificate?
curl -sI https://github.com | head -1          # HTTP: what is the answer?
```

**Part B: where is the time spent?**

```bash
python3 docs/labs/phase-01-files/shop_stub.py --port 8080      # terminal 1
curl -s -o /dev/null -w 'connect %{time_connect}s total %{time_total}s\n' localhost:8080/slow
```

Connecting is instant, but the total is about 2 seconds. Is this a network or an application problem? How do you know?

**Part C: predict, then check.** Write your prediction first.

- `curl http://no-such-host.invalid`
- `curl http://localhost:1`
- `curl https://expired.badssl.com`
- `curl -i localhost:8080/nothing`

**Part D: write the script.** Complete the five TODOs in `automation/bash/net-check.sh`, then run:

```bash
automation/bash/tests/run-tests.sh net-check
```

**Expected:** `7 passed, 0 failed`

<details><summary>Hint: my script stops without a message</summary>

`set -e` ends the script when a command fails. Put the command in an `if`, or add `|| exit CODE`.
</details>

## Day 4: Git without fear

**Part A: a real conflict.**

```bash
~/lab-files/day4-conflict-lab.sh
cd ~/shopcloud-conflict
git log --oneline --graph --all
git merge feature/free-shipping
```

One branch added free shipping. The other added rounding. The business needs **both**.

1. Open `pricing.py`. Say what is above and below `=======`.
2. Write the version that keeps both changes and remove the markers.
3. Run `python3 check_merge.py`. Expected: `Both changes survived the merge`.
4. Finish with `git add pricing.py` and `git commit`.

**Think:** choosing "accept mine" would also have removed the conflict. What would the customer have noticed?

**Part B: undo things.** In the same practice repository, cause and repair each situation:

| Situation | Command to investigate |
|---|---|
| You edited a file and want the old version | `git restore FILE` |
| You staged the wrong file | `git restore --staged FILE` |
| The last local commit message is wrong | `git commit --amend` |
| A bad commit is already shared | `git revert SHA` |
| You lost a commit after `git reset --hard HEAD~1` | `git reflog` |

**Think:** why is `revert` right for shared history and `reset` wrong?

**Part C: commit your Day 3 work** in `ecommerce-platform`:

```bash
git switch -c feature/net-check
git add automation/bash/net-check.sh
git diff --staged
git commit -m "feat: add layered network check"
```

## Day 5: review, protection and automation

**Part A: checks before every commit.**

```bash
python3 -m venv .venv
.venv/bin/pip install pre-commit==4.7.0
.venv/bin/pre-commit install
.venv/bin/pre-commit run --all-files
```

The first run downloads the tools and can take several minutes.

Prove that it works. This token is random and opens nothing:

```bash
printf 'token = "ghp_%s"\n' "$(openssl rand -hex 18)" > leak.txt
git add leak.txt
git commit -m "test: this must fail"
git restore --staged leak.txt && rm leak.txt
```

**Expected:** gitleaks reports `Failed` and no commit is created.

**Part B: protect `main`.** Add your partner first, under *Settings > Collaborators*.

```bash
OWNER="$(gh api user --jq .login)"
for repo in ecommerce-platform ecommerce-gitops; do
  gh api --method PUT "repos/$OWNER/$repo/branches/main/protection" \
    --input .github/branch-protection.json --silent
done
```

**Part C: write the setup script.** Create the branch from `main` with `git switch main && git switch -c feature/workstation-setup`. Then complete the four TODOs in `automation/bash/setup-workstation.sh`. It automates what you typed on Day 1, except for the GitHub CLI.

```bash
automation/bash/tests/run-tests.sh setup      # expected: 5 passed, 0 failed
automation/bash/setup-workstation.sh --dry-run
automation/bash/setup-workstation.sh
automation/bash/setup-workstation.sh          # second run: nothing to do
```

**Part D: get reviewed.** For each of your two branches:

```bash
git push -u origin HEAD
gh pr create --web
```

Fill in the template. Your partner must leave at least one useful comment. After approval:

```bash
gh pr merge --squash --delete-branch
git switch main && git pull
```

**Part E: prove the protection.**

```bash
git commit --allow-empty --no-verify -m "test: direct push"
git push origin main                    # must be rejected
git reset --hard origin/main            # removes only the test commit
```

**Think:** `--no-verify` skipped the local checks. What does this tell you about relying only on checks that run on a laptop?
