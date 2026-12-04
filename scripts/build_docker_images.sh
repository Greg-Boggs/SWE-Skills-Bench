#!/bin/bash
# Docker equivalent of scripts/bake_image.sh + precache_images.sh: build the images the
# Docker backend needs, locally. For every base_image in the config it builds
# <repo>-cli2168:<tag> (Claude Code 2.1.168 baked in) from docker/<lang>/Dockerfile, so
# scripts/run_batch.sh (SWE_CONTAINER_BACKEND=docker) finds them.
#
# Usage: bash scripts/build_docker_images.sh [python golang jvm ...]   (default: all buildable)
# Each image is ~2-5 GB; build only the languages you need on a small disk.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
REG=zhangyiiiiii/swe-skills-bench
# image name -> Dockerfile dir. *-ext images are full builds that already include the CLI.
declare -A DIR=( [python]=python [golang]=golang [jvm]=jvm [rust]=rust [ruby]=ruby [clojure]=clojure
                 [bazel]=bazel [pytorch]=pytorch [node-ext]=node-ext )
WANT=("$@"); [[ ${#WANT[@]} -eq 0 ]] && WANT=("${!DIR[@]}")
for n in "${WANT[@]}"; do
    d="${DIR[$n]:-}"; [[ -n "$d" ]] || { echo "no Dockerfile for '$n' (see docker/ and scripts/build_*_image.sh)"; continue; }
    if [[ "$n" == *-ext ]]; then tag="$REG-$n:latest"; else tag="$REG-$n-cli2168:latest"; fi
    if docker image inspect "$tag" >/dev/null 2>&1; then echo "[skip] $tag"; continue; fi
    echo "[build] $tag <- docker/$d"
    docker build -t "$tag" "docker/$d"
done
