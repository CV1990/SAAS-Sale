# ============================================================
# SAAS ERP+CRM Platform - Makefile
# ============================================================

.PHONY: help up-local down-local logs-local up-dev down-dev up-prod down-prod \
        shell-backend migrate seed test lint build deploy-dev deploy-prod \
        ps restart-backend clean

# Colors
GREEN  := $(shell tput -Txterm setaf 2)
YELLOW := $(shell tput -Txterm setaf 3)
WHITE  := $(shell tput -Txterm setaf 7)
CYAN   := $(shell tput -Txterm setaf 6)
RESET  := $(shell tput -Txterm sgr0)

TARGET_MAX_CHAR_NUM=20

## Show this help
help:
	@echo ''
	@echo 'Usage:'
	@echo '  ${YELLOW}make${RESET} ${GREEN}<target>${RESET}'
	@echo ''
	@echo 'Targets:'
	@awk '/^[a-zA-Z\-\_0-9]+:/ { \
		helpMessage = match(lastLine, /^## (.*)/); \
		if (helpMessage) { \
			helpCommand = substr($$1, 0, index($$1, ":")-1); \
			helpMessage = substr(lastLine, RSTART + 3, RLENGTH); \
			printf "  ${YELLOW}%-$(TARGET_MAX_CHAR_NUM)s${RESET} ${GREEN}%s${RESET}\n", helpCommand, helpMessage; \
		} \
	} \
	{ lastLine = $$0 }' $(MAKEFILE_LIST)

## Start local development environment
up-local:
	@echo "${CYAN}Starting local environment...${RESET}"
	docker compose -f docker-compose.yml up -d
	@echo "${GREEN}Local environment started!${RESET}"
	@echo "  Backend: http://localhost:8000"
	@echo "  Frontend: http://localhost:80"

## Stop local environment
down-local:
	@echo "${YELLOW}Stopping local environment...${RESET}"
	docker compose -f docker-compose.yml down

## View local logs
logs-local:
	docker compose -f docker-compose.yml logs -f

## Start dev environment (with hot reload, pgadmin, flower)
up-dev:
	@echo "${CYAN}Starting dev environment...${RESET}"
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
	@echo "${GREEN}Dev environment started!${RESET}"
	@echo "  Backend:  http://localhost:8000/docs"
	@echo "  Frontend: http://localhost:3000"
	@echo "  PgAdmin:  http://localhost:5050"
	@echo "  Flower:   http://localhost:5555"

## Stop dev environment
down-dev:
	@echo "${YELLOW}Stopping dev environment...${RESET}"
	docker compose -f docker-compose.yml -f docker-compose.dev.yml down

## Start production environment
up-prod:
	@echo "${CYAN}Starting production environment...${RESET}"
	docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
	@echo "${GREEN}Production environment started!${RESET}"

## Stop production environment
down-prod:
	@echo "${YELLOW}Stopping production environment...${RESET}"
	docker compose -f docker-compose.yml -f docker-compose.prod.yml down

## Open bash shell in backend container
shell-backend:
	docker compose exec backend /bin/bash

## Run database migrations (alembic upgrade head)
migrate:
	@echo "${CYAN}Running database migrations...${RESET}"
	docker compose exec backend alembic upgrade head
	@echo "${GREEN}Migrations complete!${RESET}"

## Seed the database with initial data
seed:
	@echo "${CYAN}Seeding database...${RESET}"
	docker compose exec backend python -m app.scripts.seed_data
	@echo "${GREEN}Database seeded!${RESET}"

## Run tests
test:
	@echo "${CYAN}Running tests...${RESET}"
	docker compose exec backend pytest tests/ -v --tb=short
	@echo "${GREEN}Tests complete!${RESET}"

## Run linting (ruff for Python, eslint for frontend)
lint:
	@echo "${CYAN}Linting Python code...${RESET}"
	docker compose exec backend ruff check app/ tests/
	@echo "${CYAN}Linting frontend code...${RESET}"
	docker compose exec frontend npm run lint
	@echo "${GREEN}Linting complete!${RESET}"

## Build all Docker images
build:
	@echo "${CYAN}Building Docker images...${RESET}"
	docker compose -f docker-compose.yml build
	@echo "${GREEN}Build complete!${RESET}"

## Deploy to dev environment on AWS
deploy-dev:
	@echo "${CYAN}Deploying to dev environment...${RESET}"
	./aws/deploy.sh dev

## Deploy to production on AWS (requires confirmation)
deploy-prod:
	@echo "${YELLOW}WARNING: You are about to deploy to PRODUCTION!${RESET}"
	@read -p "Type 'yes' to confirm: " confirm && [ "$$confirm" = "yes" ] || (echo "Aborted." && exit 1)
	@echo "${CYAN}Deploying to production...${RESET}"
	./aws/deploy.sh prod

## Show running containers
ps:
	docker compose ps

## Restart backend service
restart-backend:
	@echo "${CYAN}Restarting backend...${RESET}"
	docker compose restart backend celery-worker celery-beat
	@echo "${GREEN}Backend restarted!${RESET}"

## Remove all containers, volumes, and orphans
clean:
	@echo "${YELLOW}Cleaning up all containers and volumes...${RESET}"
	docker compose -f docker-compose.yml -f docker-compose.dev.yml down -v --remove-orphans
	docker system prune -f
	@echo "${GREEN}Cleanup complete!${RESET}"
