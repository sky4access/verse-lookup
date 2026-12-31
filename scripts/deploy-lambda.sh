#!/usr/bin/env bash
# Build and deploy the Lambda Function URL version of verse lookup.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"
ACCOUNT_ID="${AWS_ACCOUNT_ID:-}"
STACK_NAME="${STACK_NAME:-verse-lookup-lambda}"
BIBLE_BUCKET="${BIBLE_BUCKET:-}"
KRV_PATH="${KRV_PATH:-/Users/dannykim/Projects/gobible/KRV.SQLite3}"
ESV_PATH="${ESV_PATH:-/Users/dannykim/Projects/gobible/ESV.SQLite3}"
UPLOAD_BIBLE=0
SKIP_TESTS=0

usage() {
  cat <<'EOF'
Usage: ./scripts/deploy-lambda.sh [--upload-bible] [--skip-tests]

Builds the Lambda Function URL stack with SAM, deploys it, and checks
the public HTTPS URL.

  --upload-bible  Upload KRV.SQLite3 and ESV.SQLite3 to the private S3 bucket
                  before deploying. Uses KRV_PATH and ESV_PATH when set.
  --skip-tests    Skip local unit tests.

Environment overrides:
  AWS_REGION, AWS_ACCOUNT_ID, STACK_NAME, BIBLE_BUCKET, KRV_PATH, ESV_PATH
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
need_cmd curl
need_cmd python3
need_cmd sam

cd "$ROOT_DIR"

echo "Checking AWS identity..."
IDENTITY_JSON="$(aws sts get-caller-identity --output json)"
if [[ -z "$ACCOUNT_ID" ]]; then
  ACCOUNT_ID="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["Account"])' <<<"$IDENTITY_JSON")"
fi
BIBLE_BUCKET="${BIBLE_BUCKET:-verse-lookup-bible-${ACCOUNT_ID}}"

echo "Account: ${ACCOUNT_ID}"
echo "Region:  ${REGION}"
echo "Stack:   ${STACK_NAME}"

if [[ "$SKIP_TESTS" -eq 0 ]]; then
  echo "Running tests..."
  python3 -m unittest tests/test_lookup.py tests/test_lambda_app.py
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

echo "Checking Bible files in s3://${BIBLE_BUCKET}/bible/ ..."
aws s3api head-object --bucket "$BIBLE_BUCKET" --key bible/KRV.SQLite3 --region "$REGION" >/dev/null
aws s3api head-object --bucket "$BIBLE_BUCKET" --key bible/ESV.SQLite3 --region "$REGION" >/dev/null

echo "Building Lambda package..."
sam build

echo "Deploying stack ${STACK_NAME}..."
sam deploy --stack-name "$STACK_NAME" --region "$REGION"

SITE_URL="$(aws cloudformation describe-stacks \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='FunctionUrl'].OutputValue" \
  --output text)"
SITE_URL="${SITE_URL%/}"

if [[ -z "$SITE_URL" || "$SITE_URL" == "None" ]]; then
  echo "Deploy finished, but the Lambda Function URL was not found." >&2
  exit 1
fi

echo "Checking ${SITE_URL}/health ..."
HEALTH_JSON="$(curl -fsS --max-time 60 "${SITE_URL}/health")"
if [[ "$HEALTH_JSON" != *'"ok": true'* && "$HEALTH_JSON" != *'"ok":true'* ]]; then
  echo "Health check failed: ${HEALTH_JSON}" >&2
  exit 1
fi

echo
echo "Deployed: ${SITE_URL}"
echo "Health:   ${HEALTH_JSON}"
