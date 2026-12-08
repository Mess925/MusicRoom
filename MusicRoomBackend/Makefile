# Build the backend image and push it to Google Artifact Registry (GAR).
#
# One-time setup is in README.md, under "Deploying".

SHELL := /bin/bash

PROJECT_ID ?= projects-42
REGION     ?= asia-southeast1
REPOSITORY ?= musicroom
IMAGE_NAME ?= musicroom-api

REPOSITORY_PATH := $(REGION)-docker.pkg.dev/$(PROJECT_ID)/$(REPOSITORY)
IMAGE := $(REPOSITORY_PATH)/$(IMAGE_NAME)
# Carries the tag from image-build to image-push. Git ignores it.
TAG_FILE := .image-tag

.PHONY: image-build image-push prepare-release sync-main

# Fast-forward main to dev by hand, the same way the nightly release does.
sync-main:
	@bash scripts/sync_main.sh

# Open (or refresh) the release pull request. TITLE and DRY_RUN reach the script
# through the environment. See README.md, "Releasing".
prepare-release:
	@python3 scripts/prepare_release.py

# Tags are YYYYMMDD-NN (Singapore date). NN is one more than the highest tag already
# in Artifact Registry for that day, so this needs gcloud to be signed in.
image-build:
	@set -euo pipefail; \
	today=$$(TZ=Asia/Singapore date +%Y%m%d); \
	images=$$(gcloud artifacts docker images list "$(REPOSITORY_PATH)" --include-tags --format='value(package,tags)'); \
	last=$$(awk -v image="$(IMAGE)" '$$1 == image' <<< "$$images" | { grep -oE "$$today-[0-9]+" || true; } | cut -d- -f2 | sort -n | tail -1); \
	tag=$$(printf '%s-%02d' "$$today" $$((10#$${last:-0} + 1))); \
	docker build --platform linux/amd64 --provenance=false --target production -t "$(IMAGE):$$tag" .; \
	echo "$$tag" > $(TAG_FILE); \
	echo "Built $(IMAGE):$$tag"

# Pushes the image that image-build just made.
image-push:
	@set -euo pipefail; \
	tag=$$(cat $(TAG_FILE)); \
	docker push "$(IMAGE):$$tag"
