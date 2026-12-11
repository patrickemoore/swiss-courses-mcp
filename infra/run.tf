resource "google_artifact_registry_repository" "images" {
  repository_id = "swiss-courses-mcp"
  format        = "DOCKER"
  location      = var.region
  description   = "Images built by CI from main."

  cleanup_policies {
    id     = "keep-recent"
    action = "KEEP"
    most_recent_versions {
      keep_count = 3
    }
  }
  cleanup_policies {
    id     = "delete-rest"
    action = "DELETE"
    condition {
      tag_state = "ANY"
    }
  }
}

resource "google_service_account" "runtime" {
  account_id   = "swiss-courses-runtime"
  display_name = "swiss-courses-mcp runtime (no roles: it only calls public websites)"
}

resource "google_cloud_run_v2_service" "mcp" {
  name                = "swiss-courses-mcp"
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account                  = google_service_account.runtime.email
    max_instance_request_concurrency = 40
    timeout                          = "60s"
    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }
    containers {
      image = var.image
      resources {
        limits   = { cpu = "1", memory = "512Mi" }
        cpu_idle = true # billed only while handling requests
      }
      env {
        name  = "SWISS_COURSES_CONTACT"
        value = var.contact
      }
    }
  }
}

# Public, read-only data: anyone may call the MCP endpoint once var.public is true. The
# organisation's domain-restricted sharing policy must allow allUsers for this project first.
resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = var.public ? 1 : 0
  name     = google_cloud_run_v2_service.mcp.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}
