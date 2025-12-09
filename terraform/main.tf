
resource "google_cloud_run_v2_service" "default" {
  name     = var.service_name
  location = var.region

  template {
    containers {
      image = var.docker_image
      ports {
        container_port = var.docker_port
      }

      env {
        name  = "PUBSUB_ENABLED"
        value = var.pubsub_enabled
      }
      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
        env {
          name  = "JUMPSELLER_API_LOGIN"
          value = var.jumpseller_api_login
        }
        env {
          name  = "JUMPSELLER_API_TOKEN"
          value = var.jumpseller_api_token
        }
        env {
          name  = "API_HOST"
          value = var.api_host
    }
  }
}

resource "google_cloud_run_v2_service_iam_binding" "public_access" {
  project  = google_cloud_run_v2_service.default.project
  location = google_cloud_run_v2_service.default.location
  name     = google_cloud_run_v2_service.default.name

  role    = "roles/run.invoker"
  members = ["allUsers"]
}

output "service_url" {
  description = "The URL of the deployed Cloud Run service."
  value       = google_cloud_run_v2_service.default.uri
}


# activate o Secret Manager API
resource "google_project_service" "secretmanager" {
  project            = var.project_id
  service            = "secretmanager.googleapis.com"
  disable_on_destroy = false
}

# create the secret
resource "google_secret_manager_secret" "credentials" {
  project   = var.project_id
  secret_id = "ds-2526-mips-credentials"
  replication {
    auto {}
  }
  depends_on = [google_project_service.secretmanager]
}

# add a secret version with the credentials data
resource "google_secret_manager_secret_version" "credentials_version" {
  secret      = google_secret_manager_secret.credentials.id
  secret_data = base64encode(file(var.pubsub_credentials_file_path))
}

# allow the Pub/Sub service account to access the secret
resource "google_secret_manager_secret_iam_member" "accessor" {
  secret_id = google_secret_manager_secret.credentials.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${var.default_service_account_email}"
}

#  Review and Moderation Pub/Sub topics and subscriptions
resource "google_pubsub_topic" "new_review_topic" {
  name    = "new_review"
  project = var.project_id
}

resource "google_pubsub_topic" "review_moderation_topic" {
  name    = "review_moderation_topic"
  project = var.project_id
}

resource "google_pubsub_subscription" "review_moderation_topic" {
  name    = "new_review_sub"
  topic = google_pubsub_topic.new_review_topic.name //
  project = var.project_id
}

resource "google_pubsub_subscription" "moderated-review" {
  name    = "moderated_review_sub"
  topic   = google_pubsub_topic.review_moderation_topic.name
  project = var.project_id
}
# End of Pub/Sub topics and subscriptions specification
