# Reviews Moderation Prototype

This project is a simple prototype for detecting **spam** and **malicious product reviews** in an online store.  
It was built as a front-end demonstration using **HTML**, **CSS**, and **JavaScript**, showing how an admin could identify and manage suspicious reviews before they appear in a shop.

## How to run?

### Preparação do Environment

```bash
python3 -m venv .venv

source .venv/bin/activate

pip install flask requests scikit-learn spacy


```

### Correr com ScikitLearn Model AI

```bash
export AI_PROVIDER=sklearn

python3 app.py
```


### Correr com Spacy AI

```bash
export AI_PROVIDER=spacy

python3 app.py
```

### Correr com Open AI

```bash
export AI_PROVIDER=openai

export OPENAI_API_KEY="sk-Cada um cria a sua chave (mais safe)"; 

export OPENAI_MODEL="omni-moderation-latest";

python3 app.py
```

### AI Working

If the AI score exceeds a defined threshold, the review is automatically deleted; if the result is uncertain, it is flagged for manual verification by the admin. Reviews that pass all checks are marked as safe. The system includes retry and backoff mechanisms to handle API rate limits and supports a mock mode for offline testing without consuming API credits.

![AI Working](screenshots/img.PNG)


## Features

- Displays a list of examples of product reviews.  
- Detects **spam** and **malicious content** using editable text heuristics:
  - Forbidden or sensitive keywords (editable by the admin).  
  - Excessive use of links.  
  - Repeated words or “call-to-action” phrases like *buy now* or *click here*.  
  - Very short comments with links.  
- Flags each review with colored labels:
  - Red -> **Spam**  
  - Orange -> **Malicious**  
  - Green -> **Safe**
- Simple admin actions: *View details* or *Remove review*.  

## Docker Setup
   ```bash
   docker-compose up --build
   ```
## Environment Variables
- GET_REVIEWS_DISABLED: Set to "true" to disable fetching reviews from Jumpseller API.
- JUMPSERVER_API_KEY: API key for Jumpseller integration.
- JUMPSERVER_API_TOKEN: API token for Jumpseller integration.

## Terraform Deployment on GCP

### Build and tag the image:

```bash
docker build -t <your-username>/<repo>:<tag> .
```

### Push the image to Docker Hub:

```bash
docker login
docker push <your-username>/<repo>:<tag>
```

### Configure Terraform

Update `variables.tf` (set `docker_image`) then run. Note: `project_id` has no default and must be provided. The easiest way is to set it in `terraform.tfvars` (file already present) or pass it using `-var` / `TF_VAR_project_id`.

Make sure you have the Google Cloud CLI (`gcloud`) and Terraform installed and authenticated/initialized for your project first.

Example install hints:

```bash
# install gcloud (follow Google Cloud docs) and authenticate:
# https://cloud.google.com/sdk/docs/install
gcloud auth login

# install terraform: https://learn.hashicorp.com/terraform/getting-started/install
```


Then set `terraform.tfvars` like:

```hcl
# terraform.tfvars
project_id   = "your-gcp-project-id"
docker_image = "your-username/your-repo:tag"
```

And run:

````hcl
terraform init
terraform apply
````
