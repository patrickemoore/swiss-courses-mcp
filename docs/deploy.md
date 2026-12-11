# Deployment

The public instance runs on Google Cloud Run in its own project, managed with OpenTofu
(`infra/`). CI deploys every commit on `main` once all checks pass. Nothing is deployed from
a laptop and no service-account keys exist.

Live endpoint: `https://swiss-courses-mcp-53157431770.europe-west1.run.app/mcp`.

## Pieces
| Piece | Where | Notes |
| --- | --- | --- |
| Cloud Run service `swiss-courses-mcp` | `infra/main.tf` | Scales 0 to 1 instance, CPU billed only during requests, public (`allUsers` invoker) |
| Artifact Registry `swiss-courses-mcp` | `infra/main.tf` | Keeps the 3 newest images |
| Budget, Pub/Sub topic, `budget-killswitch` function | `infra/budget.tf`, `infra/killswitch.tf` | Detaches billing when actual cost reaches the budget |
| State bucket `<project>-tfstate`, deployer service account, GitHub OIDC pool | `infra/bootstrap.sh` | Created once by the project owner |

## Contract
- Variables: `project_id`, `billing_account` (both read by CI from `gs://<project>-tfstate/config.tfvars`,
  so the billing account id is not in the repo), `image` (set by CI), `region` (default
  `europe-west1`), `budget_amount` (default 1, in the billing account's currency), `contact`, `public`
  (default true; set false to keep the service private).
- Outputs: `url` (the MCP endpoint is `<url>/mcp`), `registry`, `public`.
- `infra/deploy.env` (committed): `PROJECT_ID`, `PROJECT_NUMBER`, `REGION`, `DEPLOYER`. These
  identify the project and service account; they grant nothing on their own.

## First-time setup
1. In Cloud Shell, as the owner: `bash infra/bootstrap.sh <project-id> <billing-account-id>`.
2. Commit the printed values to `infra/deploy.env`, push, fast-forward `main`.
3. The `Deploy to Cloud Run` job builds the image, applies `infra/` and smoke-tests `/mcp`.

## Organisation policy
If the project sits in an organisation that enforces domain-restricted sharing
(`iam.allowedPolicyMemberDomains`), neither the `allUsers` invoker grant nor the budget's Pub/Sub
grant to Google's billing service can be made. The owner overrides that constraint for this
project only (Organisation policies, Domain restricted sharing, Override parent's policy, Replace,
one rule: Allow all). Other projects keep the organisation's policy.

## Access from CI
`scripts/gcp_credentials.sh` writes a workload-identity credential file: GitHub's OIDC token for
the job is exchanged for a short-lived token of `deployer@`. The pool only trusts
`patrickemoore/swiss-courses-mcp` on `refs/heads/main`, so branches and forks can't deploy.

## MCP Registry
`server.json` is the entry in the official MCP Registry (`io.github.patrickemoore/swiss-courses-mcp`,
remote endpoint only). After a successful deploy the `Publish to the MCP Registry` job runs
`scripts/publish_registry.sh`: it signs in with the job's GitHub OIDC token, which proves ownership
of the `io.github.patrickemoore` namespace, and publishes if that version isn't listed yet. To
publish a change to the entry, bump `version` in both `pyproject.toml` and `server.json`
(`tests/test_server_json.py` keeps them equal).

## Known limits
USI's catalogue is behind Cloudflare, which refuses Google's and GitHub's data-centre addresses.
On the hosted instance USI shows up under `errors`; it works when you run the server locally.
