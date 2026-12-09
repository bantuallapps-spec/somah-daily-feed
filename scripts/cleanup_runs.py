#!/usr/bin/env python3
"""Delete old GitHub Actions run records; keep the latest 14 days."""
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

repo = os.environ.get("GITHUB_REPOSITORY", "")
token = os.environ.get("GH_TOKEN", "")
if not repo or not token:
    raise SystemExit("Missing GITHUB_REPOSITORY or GH_TOKEN")
headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
cutoff = datetime.now(timezone.utc) - timedelta(days=14)
url = f"https://api.github.com/repos/{repo}/actions/runs?per_page=100"
req = urllib.request.Request(url, headers=headers)
with urllib.request.urlopen(req, timeout=20) as response:
    runs = json.loads(response.read().decode("utf-8")).get("workflow_runs", [])
current = int(os.environ.get("GITHUB_RUN_ID", "0"))
deleted = 0
for run in runs:
    run_id = int(run.get("id", 0))
    if not run_id or run_id == current:
        continue
    created = datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
    if created >= cutoff:
        continue
    delete_url = f"https://api.github.com/repos/{repo}/actions/runs/{run_id}"
    delete_req = urllib.request.Request(delete_url, headers=headers, method="DELETE")
    try:
        with urllib.request.urlopen(delete_req, timeout=20) as response:
            if response.status in (204, 200):
                deleted += 1
    except urllib.error.HTTPError as exc:
        if exc.code not in (404, 410):
            raise
print(f"Deleted {deleted} workflow runs older than 14 days.")
