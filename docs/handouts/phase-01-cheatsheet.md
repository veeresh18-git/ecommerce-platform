# Phase 1 cheat sheet

## Something is broken: the order to look

1. What exactly is the error? Read all of it.
2. What changed last?
3. Which layer? DNS, TCP, TLS, HTTP, then the application log.
4. Change **one** thing, then test again.

## What the symptom usually means

| Symptom | Layer | Usual cause |
|---|---|---|
| `Could not resolve host` | DNS | wrong name, DNS server, VPN |
| `Connection refused` | TCP | nothing is listening on that port |
| Connection timed out | TCP | firewall, wrong address, routing |
| `certificate has expired` | TLS | certificate not renewed |
| 4xx | HTTP | the request is wrong: path, login, rights |
| 5xx | HTTP | the server or something behind it failed |

## Linux

| Need | Command |
|---|---|
| Permissions | `ls -l FILE` |
| Who uses a port | `ss -ltnp` or `lsof -i :8080` |
| Details of a process | `ps -fp PID` |
| Stop politely, then by force | `kill PID`, then `kill -9 PID` |
| Disk and memory | `df -h`, `free -h` |
| Follow a log | `tail -f FILE` |
| Count values | `awk '{print $5}' FILE \| sort \| uniq -c` |

Permissions: read 4, write 2, execute 1, for owner, group and others. `600` is private, `644` is readable by all, `755` is an executable for all.

## Networking

| Need | Command |
|---|---|
| Resolve a name | `dig +short NAME` |
| Test a port | `nc -zv -w 5 HOST PORT` |
| Status code only | `curl -s -o /dev/null -w '%{http_code}\n' URL` |
| Certificate dates | `openssl s_client -connect HOST:443 -servername HOST </dev/null \| openssl x509 -noout -dates` |

Ports to know: 22 SSH, 53 DNS, 80 HTTP, 443 HTTPS, 5432 PostgreSQL.

## Git

| Need | Command |
|---|---|
| New branch | `git switch -c feature/NAME` |
| See what will be committed | `git diff --staged` |
| Update from main | `git fetch && git merge origin/main` |
| Stop a merge | `git merge --abort` |
| Undo a shared commit | `git revert SHA` |
| Find lost commits | `git reflog` |
