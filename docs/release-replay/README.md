# Which image did the check cover?

A Java PR is green. The release engineer must match the required job, source revision and image offered for promotion. The tag in `imageDetail.json` can move between build and release.

```sh
python3 scripts/verify-release-handoff.py moved-tag  # HOLD, exit 1
python3 scripts/verify-release-handoff.py good       # PASS, exit 0
python3 scripts/verify-release-handoff.py stale-run  # HOLD, exit 1
python3 scripts/verify-release-handoff.py missing-test
```

The seed packet contains the original tag **format** and a synthetic registry response and digest. It pins the source for the workflow illustration. The Python check reads files and has no side effects. Reset by restoring `packet.json`.

| Trigger | Owner | Output |
| --- | --- | --- |
| GitHub PR or push | GitHub Actions, Java 21 and Gradle 8.8 | Spotless, build and tests, JAR and test logs |
| Push to GitHub main | GitHub Actions publish job, GHCR token | Separate linux/amd64 image in GHCR |
| AWS CodeBuild | AWS source revision, CodeBuild role and ECR access | Separate tagged image in ECR and a tag-based `imageDetail.json` |
| AWS promotion | Existing AWS release owner | Runtime probe and deployed image identity |

The verifier illustrates an additional digest gate. The original buildspec still emits a tag. Compare the ECR digest returned for the verified build to the runtime candidate before authorising promotion. Changing only the GitHub runner keeps GitHub scheduling and publishing. Changing the Docker builder keeps deployment under its AWS owner. GHCR evidence does not identify the ECR image.

## Local smoke

Use Docker Compose, curl and jq. In a disposable checkout, use a unique Compose project and a local override that removes the published Postgres port and maps the application port to `127.0.0.1::8080`. Start Postgres first and wait for `pg_isready -U demo -d demo`. Then build and start the app. Set `BASE_URL=http://$(docker compose port demo-app 8080)` using the same project and files. Run `DEMO_AUTH_TOKEN=bad ./scripts/demo-smoke.sh` (exit 22, unexpected 401 at create) and `./scripts/demo-smoke.sh` (exit 0). Stop the disposable project and remove its volumes. The [local transcript](smoke.txt) records the health, denied write, then create/read/list/delete/404 checks.

The first GitHub Actions replay reached the test step and received a Docker API rejection before the Postgres integration tests could start. The runner received Docker API v1.32 from the old Testcontainers client and required v1.40 or newer. Testcontainers 1.21.4 updates that negotiation while keeping the same tests and workflow. [Before](https://github.com/loftwah/aws-lab-java/actions/runs/47537173075) · [upstream release](https://github.com/testcontainers/testcontainers-java/releases/tag/1.21.4).
