output "url" {
  description = "Base URL of the service; the MCP endpoint is <url>/mcp."
  value       = google_cloud_run_v2_service.mcp.uri
}

output "registry" {
  description = "Docker registry path images are pushed to."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}

output "public" {
  description = "Whether unauthenticated callers may invoke the service."
  value       = var.public
}
