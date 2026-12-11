# Cost

Target: USD 0 a month. Expected bill for the hosted instance, assuming light use (a few thousand
requests a month):

| Component | Free tier it relies on | Expected cost |
| --- | --- | --- |
| Cloud Run (request-based, max 1 instance, scale to zero) | 2 million requests, 180,000 vCPU-seconds, 360,000 GiB-seconds a month | 0 |
| Artifact Registry (3 images of about 80 MB) | 0.5 GB storage | 0 |
| Cloud Run functions (kill switch, runs on budget updates only) | 2 million invocations | 0 |
| Cloud Build (building the kill-switch function on change) | 2,500 build-minutes a month | 0 |
| Pub/Sub, Cloud Billing budget | 10 GB a month; budgets are free | 0 |
| Cloud Storage (state and function source, a few KB) | 5 GB in US regions; europe-west1 storage costs cents per GB | < 0.01 |
| Egress to the universities' sites | Ingress to Google is free; responses to clients are small | 0 |

## Hard limit
A budget of 1 (in the billing account's currency) publishes every cost update to Pub/Sub. The
`budget-killswitch` function detaches billing from the project once actual cost reaches the
budget, which stops every paid service in it. It does not touch any other project.

Residual risk: Google reports cost with a delay of several hours, so spending can pass the budget
before the function runs. With one instance at most, request-based CPU and no paid dependencies,
that overshoot is bounded to about a franc even under abuse. Detaching billing is reversible:
re-link the billing account in the console and redeploy.
