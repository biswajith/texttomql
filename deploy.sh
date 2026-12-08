#!/usr/bin/env bash
# Text-to-MQL deployment helper for Podman.
# Usage: ./deploy.sh [up|down|logs|status|reset]
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

COMPOSE_FILE="compose.yaml"
REQUIRED_VARS=(ANTHROPIC_API_KEY API_KEY MONGO_ROOT_PASSWORD)

die() {
    echo "Error: $*" >&2
    exit 1
}

compose() {
    podman compose -f "$COMPOSE_FILE" "$@"
}

check_podman() {
    command -v podman >/dev/null 2>&1 \
        || die "podman not found. Install it (e.g. 'sudo apt install podman podman-compose' or 'sudo dnf install podman podman-compose')."
}

# Read a variable's raw value from .env without sourcing it (never printed).
env_value() {
    local line
    line=$(grep -E "^[[:space:]]*$1=" .env | tail -n 1 || true)
    line=${line#*=}
    line=${line%\"}
    line=${line#\"}
    line=${line%\'}
    line=${line#\'}
    printf '%s' "$line"
}

check_env() {
    [ -f .env ] || die ".env not found. Create it with: cp env.example .env  (then fill in the required values)"
    local missing=()
    local var
    for var in "${REQUIRED_VARS[@]}"; do
        [ -n "$(env_value "$var")" ] || missing+=("$var")
    done
    if [ "${#missing[@]}" -gt 0 ]; then
        die "missing or empty in .env: ${missing[*]}"
    fi
}

api_port() {
    local port
    port=$(env_value API_PORT)
    printf '%s' "${port:-8000}"
}

cmd_up() {
    check_podman
    check_env
    echo "Building and starting services..."
    compose up --build -d

    local port
    port=$(api_port)
    echo "Waiting for the API to become healthy (up to 120s)..."
    local i
    for i in $(seq 1 60); do
        if curl -fsS "http://localhost:${port}/health" >/dev/null 2>&1; then
            echo "API is healthy: http://localhost:${port}  (docs: http://localhost:${port}/docs)"
            return 0
        fi
        sleep 2
    done
    echo "API did not become healthy in time. Recent app logs:" >&2
    compose logs --tail 40 text-to-mql >&2 || true
    exit 1
}

cmd_down() {
    check_podman
    check_env
    echo "Stopping services (data volumes are kept)..."
    compose down
}

cmd_logs() {
    check_podman
    check_env
    compose logs -f
}

cmd_status() {
    check_podman
    check_env
    compose ps
}

cmd_reset() {
    check_podman
    check_env
    echo "WARNING: this stops the stack and DELETES its volumes:"
    echo "  - MongoDB data (all imported data and indexes)"
    echo "  - Redis cache"
    echo "  - application logs"
    local answer
    read -r -p "Type 'delete' to continue: " answer
    if [ "$answer" != "delete" ]; then
        echo "Aborted."
        exit 1
    fi
    compose down -v
    echo "Stack stopped and volumes removed."
}

case "${1:-up}" in
    up)     cmd_up ;;
    down)   cmd_down ;;
    logs)   cmd_logs ;;
    status) cmd_status ;;
    reset)  cmd_reset ;;
    -h|--help|help)
        echo "Usage: $0 [up|down|logs|status|reset]"
        echo "  up      build and start the stack, wait until the API is healthy (default)"
        echo "  down    stop the stack, keep all data"
        echo "  logs    follow logs of all services"
        echo "  status  show container status"
        echo "  reset   stop the stack and DELETE all volumes (asks for confirmation)"
        ;;
    *)
        echo "Usage: $0 [up|down|logs|status|reset]" >&2
        exit 1
        ;;
esac
