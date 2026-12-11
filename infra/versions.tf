terraform {
  required_version = ">= 1.8"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.6"
    }
  }
  # Bucket is created by bootstrap.sh; set with -backend-config="bucket=<project>-tfstate".
  backend "gcs" {
    prefix = "swiss-courses-mcp"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
