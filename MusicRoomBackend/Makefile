# Build the backend image and push it to Google Artifact Registry (GAR).
#
# One-time setup:
#   gcloud services enable artifactregistry.googleapis.com --project=projects-42
#   gcloud artifacts repositories create musicroom --repository-format=docker \
#     --location=asia-southeast1 --project=projects-42
#   gcloud auth configure-docker asia-southeast1-docker.pkg.dev
#   gcloud artifacts repositories set-cleanup-policies musicroom --project=projects-42 \
#     --location=asia-southeast1 --policy=cleanup-policy.json --no-dry-run

SHELL := /bin/bash

PROJECT_ID ?= projects-42
REGION     ?= asia-southeast1
REPOSITORY ?= musicroom
IMAGE_NAME ?= musicroom-api

IMAGE := $(REGION)-docker.pkg.dev/$(PROJECT_ID)/$(REPOSITORY)/$(IMAGE_NAME)

.PHONY: image-build image-push

# Tags are YYYYMMDD-NN: NN counts up within a day and restarts at 01 on a new day.
# VERSION holds the last tag built, and only changes when a build succeeds.
image-build:
	@set -euo pipefail; \
	today=$$(date +%Y%m%d); \
	last=$$(cat VERSION 2>/dev/null || true); \
	index=1; \
	if [[ $$last =~ ^$$today-([0-9]+)$$ ]]; then index=$$((10#$${BASH_REMATCH[1]} + 1)); fi; \
	tag=$$(printf '%s-%02d' "$$today" "$$index"); \
	docker build --platform linux/amd64 --provenance=false --target production -t "$(IMAGE):$$tag" .; \
	echo "$$tag" > VERSION; \
	echo "Built $(IMAGE):$$tag"

# Pushes the tag in VERSION, so run image-build first.
image-push:
	@set -euo pipefail; \
	tag=$$(cat VERSION); \
	docker push "$(IMAGE):$$tag"
