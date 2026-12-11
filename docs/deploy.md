# Deployment

The public instance runs on Google Cloud Run in its own project, managed with OpenTofu
(`infra/`). CI deploys every commit on `main` once all checks pass. Nothing is deployed from
a laptop and no service-account keys exist.

## Pieces
| Piece | Where | Notes |
| --- | --- | --- |
| Cloud Run service `swiss-courses-mcp` | `infra/run.tf` | Scales 0 to 1 instance, CPU billed only during requests, public (`allUsers` invoker) |
| Artifact Registry `swiss-courses-mcp` | `infra/run.tf` | Keeps the 3 newest images |
| Budget, Pub/Sub topic, `budget-killswitch` function | `infra/budget.tf`, `infra/killswitch.tf` | Detaches billing when actual cost reaches the budget |
| State bucket `<project>-tfstate`, deployer service account, GitHub OIDC pool | `infra/bootstrap.sh` | Created once by the project owner |

## Contract
- Variables: `project_id`, `billing_account` (both read by CI from `gs://<project>-tfstate/config.tfvars`,
  so the billing account id is not in the repo), `image` (set by CI), `region` (default
  `europe-west1`), `budget_amount` (default 5, in the billing account's currency), `contact`.
- Outputs: `url` (the MCP endpoint is `<url>/mcp`), `registry`.
- `infra/deploy.env` (committed): `PROJECT_ID`, `PROJECT_NUMBER`, `REGION`, `DEPLOYER`. These
  identify the project and service account; they grant nothing on their own.

## First-time setup
1. In Cloud Shell, as the owner: `bash infra/bootstrap.sh <project-id> <billing-account-id>`.
2. Commit the printed values to `infra/deploy.env`, push, fast-forward `main`.
3. The `Deploy to Cloud Run` job builds the image, applies `infra/` and smoke-tests `/mcp`.

## Access from CI
`scripts/gcp_credentials.sh` writes a workload-identity credential file: GitHub's OIDC token for
the job is exchanged for a short-lived token of `deployer@`. The pool only trusts
`patrickemoore/swiss-courses-mcp` on `refs/heads/main`, so branches and forks can't deploy.

## Known limits
USI's catalogue is behind Cloudflare, which refuses Google's and GitHub's data-centre addresses.
On the hosted instance USI shows up under `errors`; it works when you run the server locally.
