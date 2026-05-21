#!/usr/bin/env bash
# One-shot local setup: kind cluster + build + deploy (New Relic export over the internet).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec "$SCRIPT_DIR/deploy-kind.sh"
