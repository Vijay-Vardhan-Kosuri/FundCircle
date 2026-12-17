"""Shared Git + GitHub REST API automation engine for FundCircle PRs."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from pr_definitions import PRDefinition, get_developer_prs

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run(cmd: list[str], *, env: dict[str, str] | None = None, check: bool = True) -> subprocess.CompletedProcess:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=merged_env,
        capture_output=True,
        text=True,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
        )
    return proc


def _detect_github_repo(explicit_repo: str | None) -> str:
    if explicit_repo:
        return explicit_repo.strip()
    proc = _run(["git", "remote", "get-url", "origin"], check=False)
    url = (proc.stdout or "").strip()
    if not url:
        raise RuntimeError(
            "Could not detect GitHub repository from 'git remote get-url origin'. "
            "Pass --repo owner/name or add an origin remote first."
        )
    match = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", url)
    if not match:
        raise RuntimeError(f"Unsupported origin URL '{url}'. Expected a GitHub repository URL or pass --repo owner/name.")
    return match.group(1)


def _github_request(method: str, path: str, token: str, payload: dict | None = None) -> tuple[int, dict]:
    url = f"https://api.github.com{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            err_json = json.loads(raw)
        except json.JSONDecodeError:
            err_json = {"message": raw}
        return exc.code, err_json


def _auth_remote_url(repo: str, token: str) -> str:
    return f"https://x-access-token:{urllib.parse.quote(token, safe='')}@github.com/{repo}.git"


def _ensure_pr_and_merge(
    *,
    pr: PRDefinition,
    repo: str,
    base_branch: str,
    token: str,
    merge: bool,
    no_wait: bool,
    merge_method: str,
) -> None:
    owner = repo.split("/")[0]
    head_query = urllib.parse.quote(f"{owner}:{pr.branch}", safe=":")
    status_code, existing = _github_request("GET", f"/repos/{repo}/pulls?head={head_query}&state=open", token)
    if status_code == 200 and isinstance(existing, list) and existing:
        pr_obj = existing[0]
        pr_number = pr_obj["number"]
        print(f"  [PR #{pr_number}] Already open: {pr_obj.get('html_url')}")
    else:
        body = (
            f"### {pr.phase}\n\n"
            f"**Scope:** {pr.scope}\n\n"
            f"**Branch:** `{pr.branch}`\n"
            f"**Commit:** `{pr.commit_message}`\n"
        )
        c_status, created = _github_request(
            "POST",
            f"/repos/{repo}/pulls",
            token,
            {"title": pr.title, "head": pr.branch, "base": base_branch, "body": body},
        )
        if c_status not in (200, 201):
            raise RuntimeError(f"Failed to create PR for {pr.branch} ({c_status}): {created}")
        pr_number = created["number"]
        print(f"  [PR #{pr_number}] Created: {created.get('html_url')}")

    if not merge:
        return

    attempts = 1 if no_wait else 5
    for attempt in range(1, attempts + 1):
        m_status, m_res = _github_request(
            "PUT",
            f"/repos/{repo}/pulls/{pr_number}/merge",
            token,
            {
                "commit_title": f"{pr.title} (#{pr_number})",
                "merge_method": merge_method,
            },
        )
        if m_status in (200, 201):
            print(f"  [PR #{pr_number}] Merged into '{base_branch}' ({merge_method}).")
            return
        if attempt < attempts and m_status in (405, 409):
            time.sleep(2)
            continue
        if no_wait and m_status in (405, 409):
            # One quick retry after 1.5s if GitHub hasn't finished computing mergeable state
            time.sleep(1.5)
            m_status2, m_res2 = _github_request(
                "PUT",
                f"/repos/{repo}/pulls/{pr_number}/merge",
                token,
                {"commit_title": f"{pr.title} (#{pr_number})", "merge_method": merge_method},
            )
            if m_status2 in (200, 201):
                print(f"  [PR #{pr_number}] Merged into '{base_branch}' ({merge_method}).")
                return
            raise RuntimeError(f"Failed to merge PR #{pr_number} ({m_status2}): {m_res2}")
        raise RuntimeError(f"Failed to merge PR #{pr_number} ({m_status}): {m_res}")


def _process_pr(
    *,
    pr: PRDefinition,
    git_name: str,
    git_email: str,
    token: str,
    repo: str,
    base_branch: str,
    push: bool,
    merge: bool,
    allow_empty: bool,
    no_wait: bool,
    merge_method: str,
    dry_run: bool,
) -> None:
    print(f"\n==> [{pr.number:03d}] {pr.title} ({pr.branch})")
    if dry_run:
        print(f"  DRY-RUN: checkout -B {pr.branch} from {base_branch}")
        print(f"  DRY-RUN: commit '{pr.commit_message}' as {git_name} <{git_email}> (allow_empty={allow_empty})")
        if push:
            print(f"  DRY-RUN: git push -u origin {pr.branch}")
        if merge:
            print(f"  DRY-RUN: create & merge PR into {base_branch} (no_wait={no_wait})")
        return

    # Ensure we branch cleanly from latest base_branch
    _run(["git", "checkout", base_branch])
    if push:
        auth_url = _auth_remote_url(repo, token)
        _run(["git", "pull", auth_url, base_branch], check=False)

    _run(["git", "checkout", "-B", pr.branch])
    _run(["git", "config", "user.name", git_name])
    _run(["git", "config", "user.email", git_email])

    commit_cmd = ["git", "commit", "-m", pr.commit_message]
    if allow_empty:
        commit_cmd.append("--allow-empty")
    _run(commit_cmd)

    if push:
        auth_url = _auth_remote_url(repo, token)
        _run(["git", "push", "-u", auth_url, pr.branch, "--force-with-lease"])
        print(f"  Pushed branch '{pr.branch}'.")

    if push and token:
        _ensure_pr_and_merge(
            pr=pr,
            repo=repo,
            base_branch=base_branch,
            token=token,
            merge=merge,
            no_wait=no_wait,
            merge_method=merge_method,
        )

    _run(["git", "checkout", base_branch])


def run_cli(dev_num: int) -> int:
    name_env = f"DEV{dev_num}_GIT_NAME"
    email_env = f"DEV{dev_num}_GIT_EMAIL"
    token_env = f"DEVELOPER_{dev_num}_GITHUB_TOKEN"

    parser = argparse.ArgumentParser(
        description=f"FundCircle Developer {dev_num} PR Automation (PRs {'odd' if dev_num == 1 else 'even'} 001-110)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help=f"List all PRs assigned to Developer {dev_num}")

    for cmd_name in ("run", "run-all"):
        p = sub.add_parser(cmd_name, help=f"Execute Developer {dev_num} PR workflow")
        if cmd_name == "run":
            p.add_argument("--pr", type=int, nargs="+", required=True, help="Specific PR number(s), e.g. --pr 1 3 5")
        else:
            p.add_argument("--from", dest="start_pr", type=int, default=1, help="Start PR number (inclusive)")
            p.add_argument("--to", dest="end_pr", type=int, default=110, help="End PR number (inclusive)")
        p.add_argument("--repo", default=None, help="GitHub repo 'owner/name' (auto-detected from origin if omitted)")
        p.add_argument("--base", default="main", help="Target base branch (default: main)")
        p.add_argument("--push", action="store_true", help="Push branches to GitHub origin")
        p.add_argument("--merge", action="store_true", help="Create and merge GitHub PRs")
        p.add_argument("--allow-empty", action="store_true", help="Allow empty commits when no file changes are staged")
        p.add_argument("--no-wait", action="store_true", help="Merge immediately without waiting for CI status checks")
        p.add_argument("--merge-method", choices=["merge", "squash", "rebase"], default="merge", help="GitHub merge method")
        p.add_argument("--dry-run", action="store_true", help="Print planned actions without modifying git or GitHub")

    args = parser.parse_args()
    assigned = get_developer_prs(dev_num)

    if args.command == "list":
        print(f"Developer {dev_num} assigned PRs ({len(assigned)} total):")
        for pr in assigned:
            print(f"  [{pr.number:03d}] {pr.branch:38s} | {pr.title}")
        return 0

    git_name = os.getenv(name_env, "").strip()
    git_email = os.getenv(email_env, "").strip()
    token = os.getenv(token_env, "").strip()

    if not args.dry_run:
        if not git_name or not git_email:
            print(f"ERROR: Set {name_env} and {email_env} environment variables first.", file=sys.stderr)
            return 1
        if (args.push or args.merge) and not token:
            print(f"ERROR: Set {token_env} environment variable to push/merge on GitHub.", file=sys.stderr)
            return 1

    if args.command == "run":
        wanted = set(args.pr)
        selected = [pr for pr in assigned if pr.number in wanted]
        missing = wanted - {pr.number for pr in selected}
        if missing:
            print(f"WARNING: PR(s) {sorted(missing)} are not assigned to Developer {dev_num}.", file=sys.stderr)
    else:
        selected = [pr for pr in assigned if args.start_pr <= pr.number <= args.end_pr]

    if not selected:
        print("No matching PRs to process.")
        return 0

    repo = _detect_github_repo(args.repo) if (args.push or args.merge) and not args.dry_run else (args.repo or "owner/FundCircle")

    print(f"Developer {dev_num} | Repo: {repo} | Base: {args.base} | PRs queued: {len(selected)}")
    for pr in selected:
        _process_pr(
            pr=pr,
            git_name=git_name or f"Developer{dev_num}",
            git_email=git_email or f"dev{dev_num}@fundcircle.io",
            token=token,
            repo=repo,
            base_branch=args.base,
            push=args.push,
            merge=args.merge,
            allow_empty=args.allow_empty,
            no_wait=args.no_wait,
            merge_method=args.merge_method,
            dry_run=args.dry_run,
        )

    print(f"\nCompleted {len(selected)} PR(s) for Developer {dev_num}.")
    return 0
