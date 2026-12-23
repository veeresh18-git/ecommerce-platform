# ShopCloud: a DevOps training project

ShopCloud is a fictional online shop that deploys by hand once a month, breaks during sales and cannot explain its cloud bill. Over 12 weeks you build the shop and fix how it is run.

## Where we are

| Phase | Topic | Status |
|---|---|---|
| 1 | [Foundations: Linux, networking, Git](docs/phases/phase-01-foundations.md) | Ready |
| 2 | [Application: three FastAPI services and a web page](docs/phases/phase-02-application.md) | Ready |
| 3 | Containers | Not written yet |
| 4 | CI and security | Not written yet |
| 5 | Kubernetes core | Not written yet |
| 6 | Helm and traffic | Not written yet |
| 7 | GitOps with Argo CD | Not written yet |
| 8 | Terraform and AWS | Not written yet |
| 9 | Azure | Not written yet |
| 10 | Observability and SRE | Not written yet |
| 11 | Automation and FinOps | Not written yet |
| 12 | Incidents and capstone | Not written yet |

## Start here

1. Read the guide of the current phase, linked above.
2. Work through its labs, one day at a time: [Phase 1](docs/labs/phase-01-labs.md), [Phase 2](docs/labs/phase-02-labs.md).
3. Keep the cheat sheets open: [Phase 1](docs/handouts/phase-01-cheatsheet.md), [Phase 2](docs/handouts/phase-02-cheatsheet.md).

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first pull request.

## Run the shop

After the Day 6 setup:

```bash
automation/bash/shop.sh start        # then open http://localhost:3000
automation/bash/smoke-test.sh        # buys one product
automation/bash/shop.sh stop
```
