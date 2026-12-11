#!/usr/bin/env bash
# Write a keyless Google credential file that trades this job's GitHub OIDC token for a
# short-lived token of the deployer service account (workload identity federation).
# Needs PROJECT_NUMBER and DEPLOYER (from infra/deploy.env) and `id-token: write`.
set -euo pipefail
out="${1:-$RUNNER_TEMP/gcp.json}"
aud="//iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/github/providers/github"
umask 077
cat > "$out" <<JSON
{
  "type": "external_account",
  "audience": "${aud}",
  "subject_token_type": "urn:ietf:params:oauth:token-type:jwt",
  "token_url": "https://sts.googleapis.com/v1/token",
  "service_account_impersonation_url": "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/${DEPLOYER}:generateAccessToken",
  "credential_source": {
    "url": "${ACTIONS_ID_TOKEN_REQUEST_URL}&audience=https:${aud}",
    "headers": {"Authorization": "Bearer ${ACTIONS_ID_TOKEN_REQUEST_TOKEN}"},
    "format": {"type": "json", "subject_token_field_name": "value"}
  }
}
JSON
echo "GOOGLE_APPLICATION_CREDENTIALS=$out" >> "$GITHUB_ENV"
echo "CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE=$out" >> "$GITHUB_ENV"
