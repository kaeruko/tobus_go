#!/usr/bin/env bash
set -euo pipefail
script="$(cd "$(dirname "$0")" && pwd)/persist_ios_testflight_version.sh"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export RUNNER_TEMP="$tmp"
export GITHUB_STEP_SUMMARY="$tmp/summary"
export SOURCE_BUILD_NAME=1.0.50 BUILD_NAME=1.0.52 PUBSPEC_BUILD_NUMBER=56
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.invalid
export GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.invalid
git init --bare --initial-branch=main "$tmp/remote"
git clone "$tmp/remote" "$tmp/build"
cd "$tmp/build"
printf 'name: test\nversion: 1.0.50+56\n' > pubspec.yaml
printf 'old\n' > translations.dart
git add . && git commit -m initial && git push origin main
git clone "$tmp/remote" "$tmp/android"
(
  cd "$tmp/android"
  printf 'name: test\nversion: 1.0.50+58\n' > pubspec.yaml
  printf 'remote\n' > translations.dart
  git add . && git commit -m android && git push origin main
)
printf 'generated\n' > translations.dart
before="$(git rev-parse HEAD)"
bash "$script"
[[ "$(git show origin/main:pubspec.yaml | grep '^version:')" == 'version: 1.0.52+58' ]]
[[ "$(git show origin/main:translations.dart)" == remote ]]
[[ "$(git rev-parse HEAD)" == "$before" && "$(cat translations.dart)" == generated ]]
[[ "$(git diff --name-only)" == translations.dart ]]
after="$(git rev-parse origin/main)"
bash "$script"
[[ "$(git rev-parse origin/main)" == "$after" ]]
# Another version was committed while the old build was running. Do not overwrite.
export BUILD_NAME=1.0.53
if bash "$script" > "$tmp/conflict.log" 2>&1; then
  echo 'Expected version conflict failure'; exit 1
fi
grep -F 'pubspec version changed while TestFlight was building' "$tmp/conflict.log"
[[ "$(git rev-parse origin/main)" == "$after" && "$(cat translations.dart)" == generated ]]
echo 'Dirty checkout, Android suffix, idempotence and conflict regression cases passed'
