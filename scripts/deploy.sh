#!/usr/bin/env bash
# Rebuild the verse-lookup image and roll the live ECS Express Gateway service.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"
ACCOUNT_ID="${AWS_ACCOUNT_ID:-}"
BUILD_BUCKET="${BUILD_BUCKET:-}"
BIBLE_BUCKET="${BIBLE_BUCKET:-}"
CODEBUILD_PROJECT="${CODEBUILD_PROJECT:-verse-lookup}"
ECS_CLUSTER="${ECS_CLUSTER:-default}"
ECS_SERVICE="${ECS_SERVICE:-verse-lookup}"
SOURCE_KEY="${SOURCE_KEY:-source/verse-lookup-src.zip}"
KRV_PATH="${KRV_PATH:-/Users/dannykim/Projects/gobible/KRV.SQLite3}"
ESV_PATH="${ESV_PATH:-/Users/dannykim/Projects/gobible/ESV.SQLite3}"
UPLOAD_BIBLE=0
SKIP_TESTS=0

usage() {
  cat <<'EOF'
Usage: ./scripts/deploy.sh [--upload-bible] [--skip-tests]

Rebuilds the container image with CodeBuild, deploys it to the existing
ECS Express Gateway service, and checks the public HTTPS URL.

  --upload-bible  Upload KRV.SQLite3 and ESV.SQLite3 to the private S3 bucket
                  before building. Uses KRV_PATH and ESV_PATH when set.
  --skip-tests    Skip local unit tests.

Environment overrides:
  AWS_REGION, AWS_ACCOUNT_ID, BUILD_BUCKET, BIBLE_BUCKET,
  CODEBUILD_PROJECT, ECS_CLUSTER, ECS_SERVICE, KRV_PATH, ESV_PATH
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --upload-bible) UPLOAD_BIBLE=1 ;;
    --skip-tests) SKIP_TESTS=1 ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
  shift
done

need_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

need_cmd aws
need_cmd zip
need_cmd curl
need_cmd python3

cd "$ROOT_DIR"

echo "Checking AWS identity..."
IDENTITY_JSON="$(aws sts get-caller-identity --output json)"
if [[ -z "$ACCOUNT_ID" ]]; then
  ACCOUNT_ID="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["Account"])' <<<"$IDENTITY_JSON")"
fi
BUILD_BUCKET="${BUILD_BUCKET:-verse-lookup-build-${ACCOUNT_ID}}"
BIBLE_BUCKET="${BIBLE_BUCKET:-verse-lookup-bible-${ACCOUNT_ID}}"
SERVICE_ARN="arn:aws:ecs:${REGION}:${ACCOUNT_ID}:service/${ECS_CLUSTER}/${ECS_SERVICE}"

echo "Account: ${ACCOUNT_ID}"
echo "Region:  ${REGION}"

if [[ "$SKIP_TESTS" -eq 0 ]]; then
  echo "Running tests..."
  python3 -m unittest tests/test_lookup.py
else
  echo "Skipping tests."
fi

if [[ "$UPLOAD_BIBLE" -eq 1 ]]; then
  if [[ ! -f "$KRV_PATH" || ! -f "$ESV_PATH" ]]; then
    echo "Bible files not found:" >&2
    echo "  KRV_PATH=${KRV_PATH}" >&2
    echo "  ESV_PATH=${ESV_PATH}" >&2
    exit 1
  fi
  echo "Uploading Bible files to s3://${BIBLE_BUCKET}/bible/ ..."
  aws s3 cp "$KRV_PATH" "s3://${BIBLE_BUCKET}/bible/KRV.SQLite3" --region "$REGION"
  aws s3 cp "$ESV_PATH" "s3://${BIBLE_BUCKET}/bible/ESV.SQLite3" --region "$REGION"
fi

ZIP_FILE="$(mktemp -t verse-lookup-src).zip"
cleanup() {
  rm -f "$ZIP_FILE"
}
trap cleanup EXIT

echo "Packaging source..."
rm -f "$ZIP_FILE"
zip -r "$ZIP_FILE" \
  Dockerfile \
  buildspec.yml \
  requirements.txt \
  books.py \
  bootstrap.py \
  lookup.py \
  markup.py \
  parser.py \
  server.py \
  static \
  -x 'static/**/.*' '*/__pycache__/*' '*.pyc' >/dev/null

echo "Uploading source to s3://${BUILD_BUCKET}/${SOURCE_KEY} ..."
aws s3 cp "$ZIP_FILE" "s3://${BUILD_BUCKET}/${SOURCE_KEY}" --region "$REGION"

echo "Starting CodeBuild project ${CODEBUILD_PROJECT}..."
BUILD_ID="$(aws codebuild start-build \
  --project-name "$CODEBUILD_PROJECT" \
  --region "$REGION" \
  --query 'build.id' \
  --output text)"
echo "Build: ${BUILD_ID}"

while true; do
  BUILD_STATUS="$(aws codebuild batch-get-builds \
    --ids "$BUILD_ID" \
    --region "$REGION" \
    --query 'builds[0].buildStatus' \
    --output text)"
  echo "  CodeBuild status: ${BUILD_STATUS}"
  case "$BUILD_STATUS" in
    SUCCEEDED) break ;;
    FAILED|FAULT|STOPPED|TIMED_OUT)
      echo "CodeBuild did not succeed. Logs:" >&2
      aws codebuild batch-get-builds \
        --ids "$BUILD_ID" \
        --region "$REGION" \
        --query 'builds[0].logs.{group:groupName,stream:streamName,deepLink:deepLink}' \
        --output json >&2
      exit 1
      ;;
  esac
  sleep 8
done

echo "Rolling ECS service ${ECS_CLUSTER}/${ECS_SERVICE} onto the new image..."
aws ecs update-service \
  --cluster "$ECS_CLUSTER" \
  --service "$ECS_SERVICE" \
  --force-new-deployment \
  --region "$REGION" \
  --query 'service.serviceName' \
  --output text >/dev/null

echo "Waiting for the ECS service to become stable..."
aws ecs wait services-stable \
  --cluster "$ECS_CLUSTER" \
  --services "$ECS_SERVICE" \
  --region "$REGION"

SITE_URL="$(aws ecs describe-express-gateway-service \
  --service-arn "$SERVICE_ARN" \
  --region "$REGION" \
  --query 'service.activeConfigurations[0].ingressPaths[0].endpoint' \
  --output text)"

if [[ -z "$SITE_URL" || "$SITE_URL" == "None" ]]; then
  echo "Deploy finished, but the Express Gateway URL was not found." >&2
  exit 1
fi

echo "Checking ${SITE_URL}/health ..."
HEALTH_JSON="$(curl -fsS --max-time 30 "${SITE_URL}/health")"
if [[ "$HEALTH_JSON" != *'"ok": true'* && "$HEALTH_JSON" != *'"ok":true'* ]]; then
  echo "Health check failed: ${HEALTH_JSON}" >&2
  exit 1
fi

echo
echo "Deployed: ${SITE_URL}"
echo "Health:   ${HEALTH_JSON}"
