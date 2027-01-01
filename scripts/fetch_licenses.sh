#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_URL="https://github.com/Open-Interaction-Lab/Interax.git"
PINNED_COMMIT="905e1b61b9755439c98855ca504acc2728f3ee9a"
UPSTREAM_PATH="LICENSE"
DEST_DIR="${ROOT}/licenses"
DEST="${DEST_DIR}/INTERAX-LICENSE"
TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

git -C "${TMP}" init -q
git -C "${TMP}" fetch --quiet --depth=1 "${REPO_URL}" "${PINNED_COMMIT}"
FETCHED_COMMIT="$(git -C "${TMP}" rev-parse 'FETCH_HEAD^{commit}')"
if [[ "${FETCHED_COMMIT}" != "${PINNED_COMMIT}" ]]; then
  printf 'Pinned commit mismatch: expected %s, received %s\n' "${PINNED_COMMIT}" "${FETCHED_COMMIT}" >&2
  exit 1
fi

git -C "${TMP}" cat-file -e "${FETCHED_COMMIT}:${UPSTREAM_PATH}"
git -C "${TMP}" show "${FETCHED_COMMIT}:${UPSTREAM_PATH}" > "${TMP}/INTERAX-LICENSE"
if [[ ! -s "${TMP}/INTERAX-LICENSE" ]]; then
  printf 'Upstream license is missing or empty\n' >&2
  exit 1
fi

mkdir -p "${DEST_DIR}"
install -m 0644 "${TMP}/INTERAX-LICENSE" "${DEST}"
printf 'Fetched %s at %s\n' "${REPO_URL}" "${FETCHED_COMMIT}"
printf 'Source path: %s\n' "${UPSTREAM_PATH}"
sha256sum "${DEST}"
