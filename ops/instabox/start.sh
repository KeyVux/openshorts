#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
compose() {
  docker compose -f docker-compose.online.yml -f docker-compose.instabox.yml "$@"
}
if [ ! -e .env.instabox ]; then
  (umask 077; touch .env.instabox)
fi
chmod 600 .env.instabox
compose config --quiet
# Build separately to reduce peak memory and disk pressure.
for service in backend frontend renderer; do
  compose build "$service"
done
sudo mkdir -p /data/openshorts/{output,uploads,model-cache}
app_uid=$(compose run --rm --no-deps --entrypoint id backend -u)
app_gid=$(compose run --rm --no-deps --entrypoint id backend -g)
sudo chown "$app_uid:$app_gid" /data/openshorts/{output,uploads,model-cache}
compose up -d --wait --wait-timeout 180
compose ps
