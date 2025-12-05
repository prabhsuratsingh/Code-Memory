#!/usr/bin/env bash

API_URL="http://localhost:8000/ingest"
REPO_NAME=$(basename `git rev-parse --show-toplevel`)
COMMIT_HASH=$(git rev-parse HEAD)
AUTHOR=$(git log -1 --pretty=format:'%an <%ae>')
BRANCH=$(git rev-parse --abbrev-ref HEAD)
COMMIT_MESSAGE=$(git log -1 --pretty=%B)
CHANGED_FILES=$(git diff-tree --no-commit-id --name-only -r $COMMIT_HASH | jq -R -s -c 'split("\n")[:-1]')
DIFF=$(git show $COMMIT_HASH)

# timestamp now
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

payload=$(jq -n \
  --arg repo "$REPO_NAME" \
  --arg commit_hash "$COMMIT_HASH" \
  --arg author "$AUTHOR" \
  --arg branch "$BRANCH" \
  --arg diff "$DIFF" \
  --arg msg "$COMMIT_MESSAGE" \
  --argjson files "$CHANGED_FILES" \
  --arg timestamp "$TIMESTAMP" \
  '{
    repo: $repo,
    commit_hash: $commit_hash,
    author: $author,
    branch: $branch,
    diff: $diff,
    commit_message: $msg,
    changed_files: $files,
    timestamp: $timestamp
  }')

curl -s -X POST "$API_URL" \
  -H "Content-Type: application/json" \
  -d "$payload" >/dev/null 2>&1 || true
