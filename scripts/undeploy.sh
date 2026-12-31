#!/usr/bin/env bash
# Remove the ECS Express Gateway version of verse lookup.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"
ACCOUNT_ID="${AWS_ACCOUNT_ID:-}"
ECS_CLUSTER="${ECS_CLUSTER:-default}"
ECS_SERVICE="${ECS_SERVICE:-verse-lookup}"
CONFIRM=0

usage() {
  cat <<'EOF'
Usage: ./scripts/undeploy.sh --yes

Deletes the ECS Express Gateway service verse-lookup and waits until AWS
removes the service, tasks, and load balancer.

The private Bible files bucket is left in place. The Lambda stack is not
changed.

  --yes    Required. Confirms that the ECS service should be deleted.

Environment overrides:
  AWS_REGION, AWS_ACCOUNT_ID, ECS_CLUSTER, ECS_SERVICE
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
need_cmd python3

cd "$ROOT_DIR"

echo "Checking AWS identity..."
IDENTITY_JSON="$(aws sts get-caller-identity --output json)"
if [[ -z "$ACCOUNT_ID" ]]; then
  ACCOUNT_ID="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["Account"])' <<<"$IDENTITY_JSON")"
fi
SERVICE_ARN="arn:aws:ecs:${REGION}:${ACCOUNT_ID}:service/${ECS_CLUSTER}/${ECS_SERVICE}"

echo "Account: ${ACCOUNT_ID}"
echo "Region:  ${REGION}"
echo "Service: ${SERVICE_ARN}"

describe_status() {
  aws ecs describe-express-gateway-service \
    --service-arn "$SERVICE_ARN" \
    --region "$REGION" \
    --query 'service.status.statusCode' \
    --output text 2>/tmp/verse-lookup-ecs-describe.err || true
}

STATUS="$(describe_status)"
if [[ -z "$STATUS" || "$STATUS" == "None" ]]; then
  if grep -qiE 'not found|ServiceNotFound|does not exist|ResourceNotFound|ClusterNotFound' /tmp/verse-lookup-ecs-describe.err; then
    echo "ECS service ${ECS_CLUSTER}/${ECS_SERVICE} is already gone."
    exit 0
  fi
  echo "Could not describe the ECS service:" >&2
  cat /tmp/verse-lookup-ecs-describe.err >&2
  exit 1
fi

echo "Current status: ${STATUS}"

if [[ "$CONFIRM" -ne 1 ]]; then
  echo "Refusing to delete the ECS service without --yes." >&2
  usage >&2
  exit 1
fi

if [[ "$STATUS" != "DRAINING" && "$STATUS" != "INACTIVE" ]]; then
  echo "Deleting ECS Express Gateway service ${ECS_SERVICE}..."
  aws ecs delete-express-gateway-service \
    --service-arn "$SERVICE_ARN" \
    --region "$REGION" \
    --output json >/dev/null
else
  echo "ECS service is already ${STATUS}. Waiting for deletion to finish..."
fi

echo "Waiting for the ECS service to be removed..."
for _ in $(seq 1 60); do
  STATUS="$(describe_status)"
  if [[ -z "$STATUS" || "$STATUS" == "None" ]]; then
    if grep -qiE 'not found|ServiceNotFound|does not exist|ResourceNotFound|ClusterNotFound' /tmp/verse-lookup-ecs-describe.err; then
      echo "ECS service removed."
      echo "Bible files bucket was left in place."
      exit 0
    fi
    echo "Could not describe the ECS service:" >&2
    cat /tmp/verse-lookup-ecs-describe.err >&2
    exit 1
  fi
  echo "  status: ${STATUS}"
  sleep 10
done

echo "Timed out waiting for the ECS service to be removed. Last status: ${STATUS}" >&2
exit 1
