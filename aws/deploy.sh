#!/bin/bash
# ==============================================================================
# SAAS ERP+CRM Platform - AWS Deployment Script
# Usage: ./aws/deploy.sh [dev|prod]
# ==============================================================================

set -euo pipefail

ENVIRONMENT=${1:-dev}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info()    { echo -e "${BLUE}[INFO]${NC}    $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC}   $1" >&2; }

# ==============================================================================
# VALIDATION
# ==============================================================================

# 1. Validate environment argument
if [[ "$ENVIRONMENT" != "dev" && "$ENVIRONMENT" != "prod" ]]; then
  log_error "Invalid environment: '$ENVIRONMENT'. Use 'dev' or 'prod'."
  echo "Usage: $0 [dev|prod]"
  exit 1
fi

log_info "Starting deployment to environment: ${YELLOW}${ENVIRONMENT}${NC}"

# 2. Check required CLI tools
REQUIRED_TOOLS=("aws" "docker" "jq" "git")
for tool in "${REQUIRED_TOOLS[@]}"; do
  if ! command -v "$tool" &>/dev/null; then
    log_error "Required tool '$tool' not found. Please install it."
    exit 1
  fi
done
log_info "All required tools are available."

# 3. Verify AWS credentials are active
if ! aws sts get-caller-identity &>/dev/null; then
  log_error "AWS credentials are not configured or have expired. Run 'aws configure' or refresh your session."
  exit 1
fi

# ==============================================================================
# CONFIGURATION
# ==============================================================================

# 4. Load appropriate .env file (for non-secret values)
ENV_FILE="$ROOT_DIR/.env.${ENVIRONMENT}"
if [[ -f "$ENV_FILE" ]]; then
  log_info "Loading environment variables from $ENV_FILE"
  # Export only non-secret vars we need for the script itself
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
else
  log_warning "No .env.$ENVIRONMENT file found at $ENV_FILE. Relying on existing shell environment."
fi

# 5. Derive AWS configuration
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION="${AWS_REGION:-us-east-1}"
ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

# 6. Git tag for image versioning
IMAGE_TAG=$(git -C "$ROOT_DIR" rev-parse --short HEAD 2>/dev/null || echo "latest")
GIT_BRANCH=$(git -C "$ROOT_DIR" rev-parse --abbrev-ref HEAD 2>/dev/null || echo "unknown")

# 7. ECS / ECR naming
ECS_CLUSTER="saas-erp-${ENVIRONMENT}"
BACKEND_SERVICE="saas-erp-backend-${ENVIRONMENT}"
BACKEND_REPO="saas-erp-backend"
FRONTEND_REPO="saas-erp-frontend"
TASK_DEF_FAMILY="saas-erp-${ENVIRONMENT}"
TASK_DEF_FILE="$SCRIPT_DIR/ecs-task-definition.json"

# Keep track of the old task definition for rollback
OLD_TASK_DEF=""

log_info "Deployment summary:"
log_info "  AWS Account:  $AWS_ACCOUNT_ID"
log_info "  AWS Region:   $AWS_REGION"
log_info "  ECR Registry: $ECR_REGISTRY"
log_info "  Git Branch:   $GIT_BRANCH"
log_info "  Image Tag:    $IMAGE_TAG"
log_info "  ECS Cluster:  $ECS_CLUSTER"
log_info "  ECS Service:  $BACKEND_SERVICE"

# ==============================================================================
# ROLLBACK FUNCTION
# ==============================================================================

rollback() {
  log_error "Deployment failed! Initiating rollback..."
  if [[ -n "$OLD_TASK_DEF" ]]; then
    log_warning "Rolling back to previous task definition: $OLD_TASK_DEF"
    aws ecs update-service \
      --cluster "$ECS_CLUSTER" \
      --service "$BACKEND_SERVICE" \
      --task-definition "$OLD_TASK_DEF" \
      --region "$AWS_REGION" \
      --output text > /dev/null
    log_warning "Rollback initiated. Waiting for service to stabilize..."
    aws ecs wait services-stable \
      --cluster "$ECS_CLUSTER" \
      --services "$BACKEND_SERVICE" \
      --region "$AWS_REGION" || true
    log_warning "Rolled back to: $OLD_TASK_DEF"
  else
    log_warning "No previous task definition recorded — cannot roll back automatically."
  fi
  exit 1
}

trap rollback ERR

# ==============================================================================
# BUILD DOCKER IMAGES
# ==============================================================================

log_info "Building Docker images with tag: $IMAGE_TAG"

log_info "Building backend image..."
docker build \
  --tag "${BACKEND_REPO}:${IMAGE_TAG}" \
  --tag "${BACKEND_REPO}:latest" \
  --build-arg ENVIRONMENT="$ENVIRONMENT" \
  --build-arg BUILD_DATE="$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --build-arg GIT_SHA="$IMAGE_TAG" \
  "$ROOT_DIR/backend"
log_success "Backend image built: ${BACKEND_REPO}:${IMAGE_TAG}"

log_info "Building frontend image..."
docker build \
  --tag "${FRONTEND_REPO}:${IMAGE_TAG}" \
  --tag "${FRONTEND_REPO}:latest" \
  --build-arg ENVIRONMENT="$ENVIRONMENT" \
  --build-arg VITE_API_URL="${VITE_API_URL:-}" \
  --build-arg VITE_APP_NAME="${VITE_APP_NAME:-SAAS ERP+CRM}" \
  "$ROOT_DIR/frontend"
log_success "Frontend image built: ${FRONTEND_REPO}:${IMAGE_TAG}"

# ==============================================================================
# TAG IMAGES FOR ECR
# ==============================================================================

log_info "Tagging images for ECR..."

docker tag "${BACKEND_REPO}:${IMAGE_TAG}"  "${ECR_REGISTRY}/${BACKEND_REPO}:${IMAGE_TAG}"
docker tag "${BACKEND_REPO}:${IMAGE_TAG}"  "${ECR_REGISTRY}/${BACKEND_REPO}:latest"
docker tag "${FRONTEND_REPO}:${IMAGE_TAG}" "${ECR_REGISTRY}/${FRONTEND_REPO}:${IMAGE_TAG}"
docker tag "${FRONTEND_REPO}:${IMAGE_TAG}" "${ECR_REGISTRY}/${FRONTEND_REPO}:latest"

log_success "Images tagged for ECR registry: $ECR_REGISTRY"

# ==============================================================================
# AUTHENTICATE WITH ECR
# ==============================================================================

log_info "Authenticating Docker with ECR..."
aws ecr get-login-password --region "$AWS_REGION" | \
  docker login --username AWS --password-stdin "$ECR_REGISTRY"
log_success "ECR authentication successful."

# ==============================================================================
# ENSURE ECR REPOSITORIES EXIST
# ==============================================================================

for repo in "$BACKEND_REPO" "$FRONTEND_REPO"; do
  if ! aws ecr describe-repositories \
      --repository-names "$repo" \
      --region "$AWS_REGION" &>/dev/null; then
    log_info "Creating ECR repository: $repo"
    aws ecr create-repository \
      --repository-name "$repo" \
      --image-scanning-configuration scanOnPush=true \
      --region "$AWS_REGION" > /dev/null
    log_success "ECR repository created: $repo"
  else
    log_info "ECR repository already exists: $repo"
  fi
done

# ==============================================================================
# PUSH IMAGES TO ECR
# ==============================================================================

log_info "Pushing images to ECR..."

docker push "${ECR_REGISTRY}/${BACKEND_REPO}:${IMAGE_TAG}"
docker push "${ECR_REGISTRY}/${BACKEND_REPO}:latest"
log_success "Backend image pushed: ${ECR_REGISTRY}/${BACKEND_REPO}:${IMAGE_TAG}"

docker push "${ECR_REGISTRY}/${FRONTEND_REPO}:${IMAGE_TAG}"
docker push "${ECR_REGISTRY}/${FRONTEND_REPO}:latest"
log_success "Frontend image pushed: ${ECR_REGISTRY}/${FRONTEND_REPO}:${IMAGE_TAG}"

# ==============================================================================
# UPDATE ECS TASK DEFINITION
# ==============================================================================

log_info "Preparing updated ECS task definition..."

if [[ ! -f "$TASK_DEF_FILE" ]]; then
  log_error "Task definition file not found: $TASK_DEF_FILE"
  exit 1
fi

# Substitute image URIs and account/region placeholders
UPDATED_TASK_DEF=$(jq \
  --arg account_id "$AWS_ACCOUNT_ID" \
  --arg region "$AWS_REGION" \
  --arg backend_image "${ECR_REGISTRY}/${BACKEND_REPO}:${IMAGE_TAG}" \
  --arg frontend_image "${ECR_REGISTRY}/${FRONTEND_REPO}:${IMAGE_TAG}" \
  --arg env "$ENVIRONMENT" \
  '.family = "saas-erp-" + $env
  | .executionRoleArn = ("arn:aws:iam::" + $account_id + ":role/saas-erp-ecs-execution-role")
  | .taskRoleArn      = ("arn:aws:iam::" + $account_id + ":role/saas-erp-ecs-task-role")
  | .containerDefinitions |= map(
      if .name == "backend" or .name == "celery-worker" then
        .image = $backend_image
        | .secrets |= map(
            .valueFrom |= gsub("ACCOUNT_ID"; $account_id) | gsub("REGION"; $region)
          )
        | .logConfiguration.options["awslogs-region"] = $region
      elif .name == "frontend" then
        .image = $frontend_image
        | .logConfiguration.options["awslogs-region"] = $region
      else . end
    )' \
  "$TASK_DEF_FILE")

# Register the new task definition
log_info "Registering new ECS task definition..."
NEW_TASK_DEF_ARN=$(echo "$UPDATED_TASK_DEF" | \
  aws ecs register-task-definition \
    --cli-input-json /dev/stdin \
    --region "$AWS_REGION" \
    --query 'taskDefinition.taskDefinitionArn' \
    --output text)

log_success "New task definition registered: $NEW_TASK_DEF_ARN"

# ==============================================================================
# CAPTURE CURRENT TASK DEF FOR ROLLBACK
# ==============================================================================

OLD_TASK_DEF=$(aws ecs describe-services \
  --cluster "$ECS_CLUSTER" \
  --services "$BACKEND_SERVICE" \
  --region "$AWS_REGION" \
  --query 'services[0].taskDefinition' \
  --output text 2>/dev/null || echo "")

if [[ -n "$OLD_TASK_DEF" && "$OLD_TASK_DEF" != "None" ]]; then
  log_info "Previous task definition (for rollback): $OLD_TASK_DEF"
else
  log_warning "Could not retrieve previous task definition. Rollback may not be possible."
  OLD_TASK_DEF=""
fi

# ==============================================================================
# CHECK IF ECS CLUSTER/SERVICE EXISTS
# ==============================================================================

CLUSTER_STATUS=$(aws ecs describe-clusters \
  --clusters "$ECS_CLUSTER" \
  --region "$AWS_REGION" \
  --query 'clusters[0].status' \
  --output text 2>/dev/null || echo "MISSING")

if [[ "$CLUSTER_STATUS" != "ACTIVE" ]]; then
  log_error "ECS Cluster '$ECS_CLUSTER' not found or not ACTIVE (status: $CLUSTER_STATUS)."
  log_error "Deploy the CloudFormation stack first: aws cloudformation deploy --template-file aws/cloudformation.yml ..."
  exit 1
fi

SERVICE_STATUS=$(aws ecs describe-services \
  --cluster "$ECS_CLUSTER" \
  --services "$BACKEND_SERVICE" \
  --region "$AWS_REGION" \
  --query 'services[0].status' \
  --output text 2>/dev/null || echo "MISSING")

if [[ "$SERVICE_STATUS" != "ACTIVE" ]]; then
  log_error "ECS Service '$BACKEND_SERVICE' not found or not ACTIVE (status: $SERVICE_STATUS)."
  exit 1
fi

# ==============================================================================
# UPDATE ECS SERVICES
# ==============================================================================

log_info "Updating ECS service with new task definition..."
aws ecs update-service \
  --cluster "$ECS_CLUSTER" \
  --service "$BACKEND_SERVICE" \
  --task-definition "$NEW_TASK_DEF_ARN" \
  --region "$AWS_REGION" \
  --force-new-deployment \
  --output text > /dev/null

log_success "ECS service update initiated."

# ==============================================================================
# WAIT FOR DEPLOYMENT STABILITY
# ==============================================================================

TIMEOUT_MINUTES=10
log_info "Waiting for ECS service to stabilize (timeout: ${TIMEOUT_MINUTES} minutes)..."

if ! aws ecs wait services-stable \
    --cluster "$ECS_CLUSTER" \
    --services "$BACKEND_SERVICE" \
    --region "$AWS_REGION"; then
  log_error "ECS service did not stabilize within ${TIMEOUT_MINUTES} minutes."
  rollback
fi

# ==============================================================================
# POST-DEPLOYMENT VERIFICATION
# ==============================================================================

log_info "Performing post-deployment health check..."

# Get ALB DNS from SSM or CloudFormation output (best effort)
ALB_DNS=$(aws cloudformation describe-stacks \
  --stack-name "saas-erp-${ENVIRONMENT}" \
  --region "$AWS_REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='ALBDNSName'].OutputValue" \
  --output text 2>/dev/null || echo "")

if [[ -n "$ALB_DNS" && "$ALB_DNS" != "None" ]]; then
  HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" \
    --connect-timeout 10 \
    "http://${ALB_DNS}/health" || echo "000")
  if [[ "$HTTP_CODE" == "200" ]]; then
    log_success "Health check passed (HTTP $HTTP_CODE) on http://${ALB_DNS}/health"
  else
    log_warning "Health check returned HTTP $HTTP_CODE on http://${ALB_DNS}/health"
  fi
else
  log_warning "Could not determine ALB DNS — skipping HTTP health check."
fi

# ==============================================================================
# SUCCESS
# ==============================================================================

log_success "============================================================"
log_success " Deployment to ${ENVIRONMENT} completed successfully!"
log_success "============================================================"
log_success "  Image tag:      $IMAGE_TAG"
log_success "  Git branch:     $GIT_BRANCH"
log_success "  Task def ARN:   $NEW_TASK_DEF_ARN"
log_success "  ECS cluster:    $ECS_CLUSTER"
log_success "  ECS service:    $BACKEND_SERVICE"
if [[ -n "$ALB_DNS" && "$ALB_DNS" != "None" ]]; then
  log_success "  App URL:        http://${ALB_DNS}"
fi
log_success "============================================================"
