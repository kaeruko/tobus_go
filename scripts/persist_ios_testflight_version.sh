#!/usr/bin/env bash
# Publish only the marketing version; never switch or reset the build checkout.
set -euo pipefail
: "${SOURCE_BUILD_NAME:?}" "${BUILD_NAME:?}" "${PUBSPEC_BUILD_NUMBER:?}" "${RUNNER_TEMP:?}" "${GITHUB_STEP_SUMMARY:?}"
[[ "$SOURCE_BUILD_NAME" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && "$BUILD_NAME" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && "$PUBSPEC_BUILD_NUMBER" =~ ^[1-9][0-9]*$ ]] || { echo "::error::Invalid version environment"; exit 1; }
git fetch origin main
worktree="$(mktemp -d "$RUNNER_TEMP/ios-version.XXXXXX")"
git worktree add --detach "$worktree" FETCH_HEAD
# On failure preserve the worktree and stop. Never force-push or reset.
(
cd "$worktree"
[[ -z "$(git status --porcelain)" ]] || { echo "::error::Version worktree is not clean"; exit 1; }
VERSION_LINE_COUNT="$(awk '/^version:/{count++} END{print count+0}' pubspec.yaml)"
[[ "$VERSION_LINE_COUNT" -eq 1 ]] || {
  echo "::error::Expected exactly one top-level version: line in pubspec.yaml, found $VERSION_LINE_COUNT"
  exit 1
}

CURRENT_VERSION_LINE="$(awk '/^version:/{print; exit}' pubspec.yaml)"
[[ "$CURRENT_VERSION_LINE" =~ ^version:[[:space:]]*([0-9]+(\.[0-9]+){2})\+([1-9][0-9]*)[[:space:]]*$ ]] || {
  echo "::error::Unsupported current pubspec version format: $CURRENT_VERSION_LINE"
  exit 1
}

CURRENT_BUILD_NAME="${BASH_REMATCH[1]}"
CURRENT_PUBSPEC_BUILD_NUMBER="${BASH_REMATCH[3]}"

# Android advances the pubspec suffix independently of the iOS
# marketing version. Preserve its latest value, never roll it back.
[[ "$CURRENT_PUBSPEC_BUILD_NUMBER" -ge "$PUBSPEC_BUILD_NUMBER" ]] || {
  echo "::error::pubspec build number regressed while TestFlight was building. Started at $PUBSPEC_BUILD_NUMBER, got $CURRENT_PUBSPEC_BUILD_NUMBER"
  exit 1
}

if [[ "$CURRENT_BUILD_NAME" == "$BUILD_NAME" ]]; then
  echo "pubspec.yaml is already at $BUILD_NAME; no version commit is needed."
  exit 0
fi

[[ "$CURRENT_BUILD_NAME" == "$SOURCE_BUILD_NAME" ]] || {
  echo "::error::pubspec version changed while TestFlight was building. Expected $SOURCE_BUILD_NAME or $BUILD_NAME, got $CURRENT_BUILD_NAME"
  exit 1
}
SOURCE_BUILD_NAME="$SOURCE_BUILD_NAME" \
BUILD_NAME="$BUILD_NAME" \
PUBSPEC_BUILD_NUMBER="$CURRENT_PUBSPEC_BUILD_NUMBER" \
python3 - <<'PY'
import os
import re
from pathlib import Path

path = Path("pubspec.yaml")
text = path.read_text(encoding="utf-8")
pattern = re.compile(
    r"^version:\s*"
    + re.escape(os.environ["SOURCE_BUILD_NAME"])
    + r"\+"
    + re.escape(os.environ["PUBSPEC_BUILD_NUMBER"])
    + r"\s*$",
    re.MULTILINE,
)
updated, count = pattern.subn(
    f"version: {os.environ['BUILD_NAME']}+{os.environ['PUBSPEC_BUILD_NUMBER']}",
    text,
)
if count != 1:
    raise SystemExit(
        f"Expected to replace exactly one pubspec version line, replaced {count}"
    )
path.write_text(updated, encoding="utf-8")
PY

EXPECTED_VERSION_LINE="version: $BUILD_NAME+$CURRENT_PUBSPEC_BUILD_NUMBER"
ACTUAL_VERSION_LINE="$(awk '/^version:/{print; exit}' pubspec.yaml)"
[[ "$ACTUAL_VERSION_LINE" == "$EXPECTED_VERSION_LINE" ]] || {
  echo "::error::pubspec version update mismatch. Expected '$EXPECTED_VERSION_LINE', got '$ACTUAL_VERSION_LINE'"
  exit 1
}

git diff --check
git add pubspec.yaml
[[ "$(git diff --cached --name-only)" == "pubspec.yaml" ]] || { echo "::error::Unexpected staged paths"; exit 1; }
git diff --cached --quiet && {
  echo "::error::Expected pubspec.yaml version change, but no staged diff was produced"
  exit 1
}
git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -m "Bump app version to $BUILD_NAME"
git push origin HEAD:main


echo "- Persisted pubspec.yaml: $BUILD_NAME+$CURRENT_PUBSPEC_BUILD_NUMBER" >> "$GITHUB_STEP_SUMMARY"
)
git worktree remove "$worktree"
