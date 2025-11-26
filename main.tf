resource "google_cloud_run_v2_service" "default" {
  name     = var.service_name
  location = var.region

  template {
    containers {
      image = var.docker_image
      ports {
            container_port = var.docker_port
      }
    }
  }
}

resource "google_cloud_run_v2_service_iam_binding" "public_access" {
  project  = google_cloud_run_v2_service.default.project
  location = google_cloud_run_v2_service.default.location
  name     = google_cloud_run_v2_service.default.name

  role   = "roles/run.invoker"
  members = ["allUsers"]
}

output "service_url" {
  description = "The URL of the deployed Cloud Run service."
  value       = google_cloud_run_v2_service.default.uri
}

resource "google_pubsub_topic" "new-reviews" {
  name    = "new-reviews"
  project = var.project_id
}

resource "google_pubsub_topic" "reviews-moderation" {
  name    = "reviews-moderation"
  project = var.project_id
}

resource "google_pubsub_subscription" "reviews-moderation" {
  name    = "new-reviews-sub"
  topic   = google_pubsub_topic.new-reviews.name //
  project = var.project_id
}

resource "google_pubsub_subscription" "moderated-reviews" {
  name    = "moderated-reviews-sub"
  topic   = google_pubsub_topic.reviews-moderation.name
  project = var.project_id
}