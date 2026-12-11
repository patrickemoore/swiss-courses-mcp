# Hard spending limit: the budget publishes to Pub/Sub, and a function detaches billing from
# the project once actual cost reaches the budget. Billing data lags by hours, so a small
# overshoot is still possible (see docs/cost.md).

data "google_project" "this" {}

resource "google_pubsub_topic" "budget" {
  name = "budget-alerts"
}

resource "google_billing_budget" "cap" {
  billing_account = var.billing_account
  display_name    = "swiss-courses-mcp hard cap"

  budget_filter {
    projects = ["projects/${data.google_project.this.number}"]
  }
  amount {
    specified_amount {
      units = tostring(var.budget_amount)
    }
  }
  threshold_rules {
    threshold_percent = 0.5
  }
  threshold_rules {
    threshold_percent = 1.0
  }
  all_updates_rule {
    pubsub_topic = google_pubsub_topic.budget.id
  }
}

resource "google_service_account" "killswitch" {
  account_id   = "swiss-courses-killswitch"
  display_name = "Detaches billing when the budget is reached"
}

resource "google_project_iam_member" "killswitch_billing" {
  project = var.project_id
  role    = "roles/billing.projectManager"
  member  = "serviceAccount:${google_service_account.killswitch.email}"
}

resource "google_project_iam_member" "killswitch_events" {
  project = var.project_id
  role    = "roles/eventarc.eventReceiver"
  member  = "serviceAccount:${google_service_account.killswitch.email}"
}
