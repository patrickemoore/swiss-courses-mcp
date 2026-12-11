variable "project_id" {
  description = "Dedicated GCP project for this service."
  type        = string
}

variable "region" {
  description = "Cloud Run region (a Tier 1 region keeps free-tier pricing)."
  type        = string
  default     = "europe-west1"
}

variable "billing_account" {
  description = "Billing account id (XXXXXX-XXXXXX-XXXXXX) the budget is created on."
  type        = string
}

variable "image" {
  description = "Container image to run, set by CI to the pushed image's digest."
  type        = string
}

variable "budget_amount" {
  description = "Monthly budget in the billing account's currency. Reaching it detaches billing."
  type        = number
  default     = 1
}

variable "contact" {
  description = "Contact put in the User-Agent sent to universities."
  type        = string
  default     = "https://github.com/patrickemoore/swiss-courses-mcp/issues"
}

variable "public" {
  description = "Grant allUsers the invoker role (needs domain-restricted sharing lifted for the project)."
  type        = bool
  default     = true
}
