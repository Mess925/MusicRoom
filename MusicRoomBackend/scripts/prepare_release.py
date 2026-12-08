"""Open the release pull request: one empty commit on top of main, plus a changelog.

Run from MusicRoomBackend/:  make prepare-release TITLE="Add room search"
If a release pull request is already open, its changelog is refreshed instead.
DRY_RUN=1 prints the pull request without pushing or changing anything on GitHub.

Needs git and a signed-in gh. Your checked-out branch and files are not touched.
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PREFIX = "RELEASE:"
MARKED = re.compile(r"<!-- changelog:start.*?<!-- changelog:end -->", re.DOTALL)
ROOT = Path(__file__).resolve().parents[2]


def run(*command: str, stdin: str = "") -> str:
    result = subprocess.run(
        command, cwd=ROOT, input=stdin, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        sys.exit(f"`{' '.join(command)}` failed:\n{result.stderr.strip()}")
    return result.stdout.strip()


def tags_matching(pattern: str, *options: str) -> list[str]:
    return run("git", "tag", "--list", pattern, "--sort=-version:refname", *options).split()


def latest_image() -> str:
    """The "image-*" tag the deploy will pick up. It has to be on main already."""
    images = tags_matching("image-*")
    if not images:
        sys.exit('No image yet: merge a pull request labelled "Build & Push Image" into dev.')
    if images[0] not in tags_matching("image-*", "--merged", "origin/main"):
        sys.exit(f"The latest image ({images[0]}) is not on main yet. Run `make sync-main` first.")
    return images[0]


def build_changelog() -> str:
    """What the latest image has that the last release (a backend-* tag) did not."""
    image = latest_image()
    end = f"{image}^{{commit}}"
    tags = tags_matching("backend-*", "--merged", end)
    since = f"Changes since `{tags[0]}`" if tags else "First release: everything"
    commit_range = f"{tags[0]}..{end}" if tags else end

    new_commits = set(run("git", "rev-list", commit_range).split())
    merged = json.loads(
        run(
            *("gh", "pr", "list", "--state", "merged", "--limit", "200"),
            *("--json", "number,title,author,mergeCommit"),
        )
    )
    # Authors are written without "@" so that a release doesn't notify everyone in it.
    pull_requests = [
        f"- #{pr['number']} {pr['title']} ({pr['author']['login']})"
        for pr in sorted(merged, key=lambda pr: pr["number"])
        if (pr["mergeCommit"] or {}).get("oid") in new_commits
        and not pr["title"].startswith(PREFIX)
    ]
    # The path ":/" (the whole repo) leaves out the empty commits of earlier releases.
    commits = run(
        "git", "log", "--no-merges", "--reverse", "--format=- %h %s", commit_range, "--", ":/"
    )

    changelog = (ROOT / ".github/release-pr-template.md").read_text().strip()
    for name, value in {
        "IMAGE": image.removeprefix("image-"),
        "SINCE": since,
        "SHA": run("git", "rev-parse", "--short", end),
        "PULL_REQUESTS": "\n".join(pull_requests) or "_None._",
        # GitHub rejects descriptions over 65536 characters.
        "COMMITS": commits[:50000] or "_None._",
    }.items():
        changelog = changelog.replace("{{" + name + "}}", value)
    return changelog


def main() -> None:
    given = os.environ.get("TITLE", "").strip()
    name = re.sub(r"^release:", "", given, flags=re.IGNORECASE).strip()
    dry_run = bool(os.environ.get("DRY_RUN"))

    open_prs = json.loads(
        run("gh", "pr", "list", "--base", "main", "--state", "open", "--json", "number,title,body")
    )
    existing = next((pr for pr in open_prs if pr["title"].startswith(PREFIX)), None)
    if not name and not existing:
        sys.exit('Give the release a title: make prepare-release TITLE="Add room search"')
    title = f"{PREFIX} {name}" if name else existing["title"]

    run("git", "fetch", "--quiet", "--tags", "origin", "main")
    changelog = build_changelog()

    if existing:
        # Keep whatever was written outside the markers.
        body = existing["body"].replace("\r\n", "\n")
        if MARKED.search(body):
            body = MARKED.sub(lambda _: changelog, body, count=1)
        else:
            body = f"{body}\n\n{changelog}".strip()
    else:
        body = changelog

    if dry_run:
        action = f"refresh #{existing['number']}" if existing else "open a pull request"
        print(f"Dry run, would {action}:\n\n{title}\n\n{body}")
        return

    if existing:
        number = str(existing["number"])
        run("gh", "pr", "edit", number, "--title", title, "--body-file", "-", stdin=body)
        url = run("gh", "pr", "view", number, "--json", "url", "--jq", ".url")
        print(f"Refreshed the open release pull request: {url}")
    else:
        # Make the empty commit without checking anything out.
        commit = run("git", "commit-tree", "origin/main^{tree}", "-p", "origin/main", "-m", title)
        branch = f"release/{datetime.now(ZoneInfo('Asia/Singapore')):%Y%m%d-%H%M%S}"
        run("git", "push", "--quiet", "origin", f"{commit}:refs/heads/{branch}")
        url = run(
            *("gh", "pr", "create", "--base", "main", "--head", branch),
            *("--title", title, "--body-file", "-"),
            stdin=body,
        )
        print(f"Opened {url}")

    print(
        'Review the changelog, add the label "ready for release", then merge it with a merge '
        "commit to deploy."
    )


if __name__ == "__main__":
    main()
