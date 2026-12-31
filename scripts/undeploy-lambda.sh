#!/usr/bin/env bash
# Remove the Lambda Function URL version of verse lookup.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"
STACK_NAME="${STACK_NAME:-verse-lookup-lambda}"
CONFIRM=0

usage() {
  cat <<'EOF'
Usage: ./scripts/undeploy-lambda.sh --yes

Deletes the verse-lookup-lambda CloudFormation stack, including the
Lambda function and its public Function URL.

The private Bible files bucket is left in place. The ECS service is not
changed.

  --yes    Required. Confirms that the Lambda stack should be deleted.

Environment overrides:
  AWS_REGION, STACK_NAME
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --yes) CONFIRM=1 ;;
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
need_cmd sam

cd "$ROOT_DIR"

echo "Checking AWS identity..."
aws sts get-caller-identity --region "$REGION" >/dev/null

echo "Region: ${REGION}"
echo "Stack:  ${STACK_NAME}"

if ! aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$REGION" >/tmp/verse-lookup-lambda-describe.out 2>/tmp/verse-lookup-lambda-describe.err; then
  if grep -qiE 'does not exist|ValidationError' /tmp/verse-lookup-lambda-describe.err; then
    echo "Stack ${STACK_NAME} is already gone."
    exit 0
  fi
  echo "Could not describe stack ${STACK_NAME}:" >&2
  cat /tmp/verse-lookup-lambda-describe.err >&2
  exit 1
fi

STACK_STATUS="$(aws cloudformation describe-stacks \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --query 'Stacks[0].StackStatus' \
  --output text)"
echo "Current status: ${STACK_STATUS}"

if [[ "$CONFIRM" -ne 1 ]]; then
  echo "Refusing to delete the Lambda stack without --yes." >&2
  usage >&2
  exit 1
fi

echo "Deleting stack ${STACK_NAME}..."
sam delete --stack-name "$STACK_NAME" --region "$REGION" --no-prompts

if aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$REGION" >/dev/null 2>/tmp/verse-lookup-lambda-describe.err; then
  echo "Stack ${STACK_NAME} is still present after sam delete." >&2
  exit 1
fi

echo "Lambda stack removed."
echo "Bible files bucket was left in place."
