#!/usr/bin/env bash
# One-time setup, run by the project owner in Cloud Shell:
#   bash infra/bootstrap.sh <project-id> <billing-account-id>
# Creates the project, links billing, enables APIs, creates the state bucket, a deployer
# service account and keyless GitHub OIDC access for pushes to main. Safe to re-run.
set -euo pipefail
PROJECT="$1"; BILLING="$2"; REPO="patrickemoore/swiss-courses-mcp"; REGION="europe-west1"
SA="deployer@${PROJECT}.iam.gserviceaccount.com"

gcloud projects describe "$PROJECT" >/dev/null 2>&1 || gcloud projects create "$PROJECT" --name="swiss-courses-mcp"
gcloud billing projects link "$PROJECT" --billing-account="$BILLING"
gcloud config set project "$PROJECT"
NUMBER="$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')"

gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com \
  cloudfunctions.googleapis.com eventarc.googleapis.com pubsub.googleapis.com \
  billingbudgets.googleapis.com cloudbilling.googleapis.com iam.googleapis.com \
  iamcredentials.googleapis.com sts.googleapis.com storage.googleapis.com \
  cloudresourcemanager.googleapis.com serviceusage.googleapis.com logging.googleapis.com

BUCKET="${PROJECT}-tfstate"
gcloud storage buckets describe "gs://$BUCKET" >/dev/null 2>&1 || \
  gcloud storage buckets create "gs://$BUCKET" --location="$REGION" --uniform-bucket-level-access
gcloud storage buckets update "gs://$BUCKET" --versioning
# Values CI needs but that need not be public live next to the state.
printf 'project_id = "%s"\nbilling_account = "%s"\n' "$PROJECT" "$BILLING" | \
  gcloud storage cp - "gs://$BUCKET/config.tfvars"

gcloud iam service-accounts describe "$SA" >/dev/null 2>&1 || \
  gcloud iam service-accounts create deployer --display-name="CI deployer (GitHub main)"
for role in run.admin artifactregistry.admin iam.serviceAccountAdmin iam.serviceAccountUser \
  storage.admin pubsub.admin cloudfunctions.admin eventarc.admin \
  resourcemanager.projectIamAdmin serviceusage.serviceUsageConsumer; do
  gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$SA" \
    --role="roles/$role" --condition=None --quiet >/dev/null
done
# Budgets live on the billing account.
gcloud billing accounts add-iam-policy-binding "$BILLING" --member="serviceAccount:$SA" \
  --role="roles/billing.costsManager" >/dev/null
# Function builds run as the default compute service account in new projects.
gcloud projects add-iam-policy-binding "$PROJECT" --condition=None --quiet >/dev/null \
  --member="serviceAccount:${NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/cloudbuild.builds.builder"

gcloud iam workload-identity-pools describe github --location=global >/dev/null 2>&1 || \
  gcloud iam workload-identity-pools create github --location=global --display-name="GitHub"
gcloud iam workload-identity-pools providers describe github --location=global \
  --workload-identity-pool=github >/dev/null 2>&1 || \
  gcloud iam workload-identity-pools providers create-oidc github --location=global \
    --workload-identity-pool=github --issuer-uri="https://token.actions.githubusercontent.com" \
    --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
    --attribute-condition="assertion.repository=='${REPO}' && assertion.ref=='refs/heads/main'"
gcloud iam service-accounts add-iam-policy-binding "$SA" --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/projects/${NUMBER}/locations/global/workloadIdentityPools/github/attribute.repository/${REPO}" >/dev/null

echo "PROJECT_ID=$PROJECT"
echo "PROJECT_NUMBER=$NUMBER"
echo "DEPLOYER=$SA"
