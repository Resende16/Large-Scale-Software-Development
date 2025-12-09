variable "project_id" {
  description = "The Google Cloud project ID."
  type        = string
}

variable "region" {
  description = "The region where resources will be deployed."
  type        = string
  default     = "europe-west1"
}

variable "service_name" {
  description = "The name for the Cloud Run service."
  type        = string
  default     = "dsle-review-moderation"
}

variable "docker_image" {
  description = "Container image to deploy to Cloud Run (including tag)."
  type        = string
  default     = "us-docker.pkg.dev/cloudrun/container/hello"
}

variable "docker_port" {
  description = "Http port to deploy to Cloud Run."
  type        = string
  default     = "5000"
}

variable "pubsub_credentials_file_path" {
  description = "Path to the Pub/Sub credentials file."
  type        = string
  default     = "./path-to-your-credentials.json"
}

variable "pubsub_enabled" {
  description = "Flag to enable Pub/Sub integration."
  type        = bool
  default     = false
}

variable "default_service_account_email" {
  description = "The email of the default Compute Engine service account."
  type        = string
  default     = ""
}

variable "jumpseller_api_login" {
  description = "Jumpseller API login credential."
  type        = string
  default     = ""
}
variable "jumpseller_api_token" {
  description = "Jumpseller API token credential."
  type        = string
  default     = ""
}

variable "api_host" {
  description = "The host URL for the API."
  type        = string
  default     = ""
}