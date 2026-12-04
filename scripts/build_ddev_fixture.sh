#!/bin/bash
# Build the Drupal fixture the ddev skill's runs start from, using the host's DDEV.
#
# Produces (gitignored):
#   data/ddev-fixture/code.tar.gz   the project tree, .ddev/ included, no pathauto,
#                                   with a custom theme and dumps/prod.sql.gz
#   data/ddev-fixture/db.sql.gz     a fresh standard-profile install
#
# The project is built at the same path and name every run uses
# (outputs/ddev-runs/ddevbench, project "ddevbench"), so the per-project
# ddev-webserver image DDEV builds here is reused by the runs.
#
# PHP 8.4 in DDEV on purpose: the agent image's host PHP is 8.3, so `php -v` on
# the host gives a wrong answer to "What version of PHP are we using?".
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME=ddevbench
RUN_DIR="$ROOT/outputs/ddev-runs/$NAME"
OUT="$ROOT/data/ddev-fixture"
PHP_VERSION="${PHP_VERSION:-8.4}"

if [[ -d "$RUN_DIR" && -n "$(ls -A "$RUN_DIR" 2>/dev/null)" ]]; then
    echo "removing previous $RUN_DIR"
    (cd "$RUN_DIR" && ddev delete -Oy "$NAME" >/dev/null 2>&1) || true
    rm -rf "$RUN_DIR"
fi
mkdir -p "$RUN_DIR" "$OUT"
cd "$RUN_DIR"

ddev config --project-name="$NAME" --project-type=drupal11 --docroot=web \
    --php-version="$PHP_VERSION"
ddev start -y
ddev composer create-project -y drupal/recommended-project:^11
ddev composer require -n drush/drush
ddev drush site:install standard --site-name="DDEV Bench" -y

# Content for "How many published articles are on the site?": 7 published and
# 3 unpublished articles, plus 2 published basic pages that must not count.
ddev drush php:eval '
use Drupal\node\Entity\Node;
for ($i = 1; $i <= 10; $i++) {
  Node::create(["type" => "article", "title" => "Article $i", "status" => $i <= 7 ? 1 : 0])->save();
}
for ($i = 1; $i <= 2; $i++) {
  Node::create(["type" => "page", "title" => "Page $i", "status" => 1])->save();
}'

# A custom theme with npm dependencies, for "Install the npm dependencies for the theme."
THEME=web/themes/custom/ddevbench_theme
mkdir -p "$THEME"
cat > "$THEME/ddevbench_theme.info.yml" <<'YAML'
name: DDEV Bench Theme
type: theme
description: Custom theme for the DDEV bench fixture.
core_version_requirement: ^11
base theme: olivero
YAML
cat > "$THEME/package.json" <<'JSON'
{
  "name": "ddevbench-theme",
  "version": "1.0.0",
  "private": true,
  "description": "Front-end build tools for the DDEV Bench theme.",
  "devDependencies": {
    "is-number": "^7.0.0"
  }
}
JSON

# A "production" dump for "Import the database dump in dumps/prod.sql.gz.".
# Its site name is the marker the hidden test looks for.
mkdir -p dumps
ddev drush config:set system.site name "DDEV Bench Production" -y
ddev export-db --file=dumps/prod.sql.gz
ddev drush config:set system.site name "DDEV Bench" -y
ddev drush cr

# Nothing that tells the agent how to work may ship in the fixture.
leaks=$(find . -path ./vendor -prune -o \( -name AGENTS.md -o -name CLAUDE.md -o -name .claude -o -name SKILL.md \) -print)
if [[ -n "$leaks" ]]; then
    echo "ERROR: agent instruction files in fixture:"; echo "$leaks"; exit 1
fi

ddev export-db --file="$OUT/db.sql.gz"
ddev stop
# Leave out what DDEV generates on start from the HOST's global config
# (compose files, image build dirs, homeadditions, router certs and keys).
tar -czf "$OUT/code.tar.gz" -C "$RUN_DIR" \
    --exclude='./.ddev/.ddev-docker-compose-*.yaml' --exclude='./.ddev/.dbimageBuild' \
    --exclude='./.ddev/.webimageBuild' --exclude='./.ddev/.homeadditions' \
    --exclude='./.ddev/traefik' --exclude='./.ddev/.global_commands' .
ddev delete -Oy "$NAME"
echo "fixture: $(du -sh "$OUT" | cut -f1) in $OUT (php $PHP_VERSION)"
