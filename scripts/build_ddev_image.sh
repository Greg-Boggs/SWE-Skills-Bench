#!/bin/bash
# Build swe-skills-bench-ddev:latest, the agent image for the ddev skill.
# Needs the CLI-baked python image (scripts/build_docker_images.sh python) and
# DDEV installed on this host; the host's ddev binary is copied in.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DDEV_BIN="$(command -v ddev)" || { echo "ddev not found on this host" >&2; exit 1; }
mkdir -p "$ROOT/docker/ddev/bin"
cp "$DDEV_BIN" "$ROOT/docker/ddev/bin/ddev"
docker build -t swe-skills-bench-ddev:latest \
    --build-arg HOST_UID="$(id -u)" --build-arg HOST_GID="$(id -g)" \
    --build-arg DOCKER_GID="$(stat -c %g /var/run/docker.sock)" \
    "$ROOT/docker/ddev"
echo "built swe-skills-bench-ddev:latest ($("$DDEV_BIN" --version))"
