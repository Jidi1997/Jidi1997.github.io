#!/usr/bin/env python3
"""Sync local mapped assets into personal_web_build, build Jekyll, and deploy main + gh-pages."""

from __future__ import annotations

import argparse
from datetime import datetime
import glob
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = Path(__file__).resolve().parent / "asset_manifest.yml"


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd: list[str], cwd: Path = REPO_ROOT, env: dict[str, str] | None = None, check: bool = True) -> subprocess.CompletedProcess:
    """Run a subprocess in REPO_ROOT and return the result."""
    return subprocess.run(cmd, cwd=str(cwd), env=env, text=True, capture_output=True, check=check)


def validate_source(src: Path, rule: str | None) -> tuple[bool, str]:
    """Validate source file integrity before copying to prevent half-written drafts."""
    if not src.exists() or not src.is_file():
        return False, "missing"
    size = src.stat().st_size
    if size == 0:
        return False, "empty (0 bytes)"
    if rule == "pdf":
        with src.open("rb") as f:
            if f.read(5) != b"%PDF-":
                return False, "invalid PDF header"
    elif rule == "html":
        text = src.read_text(encoding="utf-8", errors="ignore")[:2048].lower()
        if "<html" not in text and "<!doctype html" not in text:
            return False, "invalid HTML header"
    return True, f"{size:,} bytes"


def inspect_manifest(manifest: dict, only_ids: set[str] | None = None) -> tuple[list[dict], list[str]]:
    """Compare each mapping's source against its targets and inspect git status."""
    rows: list[dict] = []
    for item in manifest.get("mappings", []):
        if only_ids is not None and item.get("id") not in only_ids:
            continue
        src = Path(item["source"]).expanduser()
        ok, detail = validate_source(src, item.get("validate"))
        if not ok:
            rows.append({"item": item, "status": "INVALID_SRC", "detail": detail, "src_hash": None})
            continue

        src_hash = sha256_file(src)
        mtime_str = datetime.fromtimestamp(src.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        target_diffs = []
        for rel_t in item.get("targets", []):
            tgt = REPO_ROOT / rel_t
            if not tgt.exists() or sha256_file(tgt) != src_hash:
                target_diffs.append(rel_t)
        webp_rel = item.get("webp_target")
        if webp_rel and not (REPO_ROOT / webp_rel).exists():
            target_diffs.append(webp_rel)

        status = "CHANGED" if target_diffs else "IN_SYNC"
        rows.append({
            "item": item,
            "status": status,
            "detail": f"{detail}, mtime {mtime_str}",
            "src_hash": src_hash,
            "changed_targets": target_diffs,
        })

    git_res = run_cmd(["git", "status", "--porcelain"], check=False)
    dirty = [line for line in git_res.stdout.splitlines() if line.strip()]
    return rows, dirty


def print_status(rows: list[dict], dirty: list[str]) -> None:
    """Print a concise status table of mapped assets and uncommitted repo edits."""
    print("=== Asset Mapping Status (personal_web_build) ===")
    for r in rows:
        mid = r["item"]["id"]
        st = r["status"]
        det = r["detail"]
        print(f"  [{st:11s}] {mid:15s} | {det}")
    if dirty:
        print("\n=== Uncommitted Repo Changes ===")
        for line in dirty:
            print(f"  {line}")
    else:
        print("\n=== Uncommitted Repo Changes: None ===")


def apply_sync(rows: list[dict]) -> list[str]:
    """Copy changed mapped assets into personal_web_build and refresh cache-busters."""
    synced_ids: list[str] = []
    for r in rows:
        if r["status"] != "CHANGED":
            continue
        item = r["item"]
        src = Path(item["source"]).expanduser()

        for pattern in item.get("pre_build_glob_remove", []):
            for match in glob.glob(str(REPO_ROOT / pattern)):
                os.remove(match)
                print(f"  Removed stale artifact: {os.path.relpath(match, REPO_ROOT)}")

        for rel_t in item.get("targets", []):
            tgt = REPO_ROOT / rel_t
            tgt.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, tgt)
            print(f"  Synced -> {rel_t}")

        webp_rel = item.get("webp_target")
        if webp_rel:
            from PIL import Image

            webp_tgt = REPO_ROOT / webp_rel
            webp_tgt.parent.mkdir(parents=True, exist_ok=True)
            max_w = int(item.get("webp_max_width", 2200))
            with Image.open(src) as im:
                if im.width > max_w:
                    new_h = round(im.height * max_w / im.width)
                    im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
                im.save(webp_tgt, "WEBP", quality=85, method=6)
            print(f"  Generated WebP -> {webp_rel} ({webp_tgt.stat().st_size:,} bytes)")

        cb = item.get("cache_bust")
        if cb:
            ver = datetime.fromtimestamp(src.stat().st_mtime).strftime("%Y%m%d")
            pat = re.compile(cb["pattern"])
            rep = f"{cb['replacement_prefix']}{ver}"
            for rel_f in cb.get("files", []):
                fpath = REPO_ROOT / rel_f
                if fpath.exists():
                    txt = fpath.read_text(encoding="utf-8")
                    new_txt, n = pat.subn(rep, txt)
                    if n > 0 and new_txt != txt:
                        fpath.write_text(new_txt, encoding="utf-8")
                        print(f"  Cache-busted ({rep}) in {rel_f}")

        synced_ids.append(item["id"])
    return synced_ids


def build_jekyll() -> None:
    """Build Jekyll site locally with UTF-8 locale and Homebrew Ruby."""
    print("\n=== Building Jekyll (_site) ===")
    env = os.environ.copy()
    env["LC_ALL"] = "en_US.UTF-8"
    env["LANG"] = "en_US.UTF-8"
    env["PATH"] = f"/opt/homebrew/opt/ruby/bin:/opt/homebrew/bin:/opt/miniconda3/bin:{env.get('PATH', '')}"
    res = subprocess.run(["bundle", "exec", "jekyll", "build"], cwd=str(REPO_ROOT), env=env, text=True)
    if res.returncode != 0:
        raise RuntimeError("Jekyll build failed.")


def assert_manifest_ignored() -> None:
    """Hard safety check ensuring private local manifest is gitignored."""
    res = run_cmd(["git", "check-ignore", "-q", "bin/asset_manifest.yml"], check=False)
    if res.returncode != 0:
        raise RuntimeError("SAFETY ABORT: bin/asset_manifest.yml is NOT ignored by .gitignore!")


def deploy_branches(manifest: dict, synced_ids: list[str], commit_msg: str | None) -> None:
    """Commit/push main and sync _site/ to gh-pages via temporary worktree."""
    assert_manifest_ignored()
    default_branch = manifest.get("default_branch", "main")
    deploy_branch = manifest.get("deploy_branch", "gh-pages")

    # Stage everything except workflows (PAT lacks workflow scope) and gitignored manifest
    run_cmd(["git", "add", "-A", "--", ".", ":!.github/workflows"])
    status = run_cmd(["git", "status", "--porcelain"]).stdout.strip()
    if status:
        msg = commit_msg or (
            f"Sync mapped assets ({', '.join(synced_ids)})" if synced_ids else "Update personal website"
        )
        run_cmd(["git", "commit", "-m", msg])
        print(f"  Committed on {default_branch}: {msg}")
    else:
        print(f"  No new changes to commit on {default_branch}.")

    run_cmd(["git", "push", "origin", default_branch])
    print(f"  Pushed origin/{default_branch}")

    # Sync _site to gh-pages via temporary worktree
    wt_dir = Path("/tmp/gh-pages-deploy")
    if wt_dir.exists():
        shutil.rmtree(wt_dir)
    run_cmd(["git", "fetch", "origin", deploy_branch])
    run_cmd(["git", "worktree", "add", str(wt_dir), f"origin/{deploy_branch}"])
    try:
        subprocess.run(
            ["rsync", "-a", "--delete", "--exclude=.git", "--exclude=.github", "--exclude=.nojekyll", "--exclude=CNAME", "--exclude=AGENTS.md", f"{REPO_ROOT / '_site'}/", f"{wt_dir}/"],
            check=True,
        )
        wt_status = run_cmd(["git", "status", "--porcelain"], cwd=wt_dir).stdout.strip()
        if wt_status:
            msg = commit_msg or (
                f"Deploy site ({', '.join(synced_ids)})" if synced_ids else "Deploy updated site"
            )
            run_cmd(["git", "add", "-A"], cwd=wt_dir)
            run_cmd(["git", "commit", "-m", msg], cwd=wt_dir)
            run_cmd(["git", "push", "origin", f"HEAD:{deploy_branch}"], cwd=wt_dir)
            run_cmd(["git", "branch", "-f", deploy_branch, f"origin/{deploy_branch}"])
            print(f"  Pushed origin/{deploy_branch}")
        else:
            print(f"  {deploy_branch} is already up to date.")
    finally:
        run_cmd(["git", "worktree", "remove", "--force", str(wt_dir)], check=False)
        if wt_dir.exists():
            shutil.rmtree(wt_dir, ignore_errors=True)


def verify_live(manifest: dict, only_ids: set[str] | None = None) -> None:
    """Verify live HTTP 200 status for homepage and mapped targets."""
    site_url = manifest["site_url"].rstrip("/")
    print(f"\n=== Verifying Live Site ({site_url}) ===")
    time.sleep(10)
    ts = int(time.time())
    urls = [f"{site_url}/?nocache={ts}"]
    for item in manifest.get("mappings", []):
        if only_ids is not None and item.get("id") not in only_ids:
            continue
        for rel_t in item.get("targets", []):
            urls.append(f"{site_url}/{rel_t}?nocache={ts}")

    for url in urls:
        req = urllib.request.Request(url, method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                print(f"  [OK {resp.status}] {url.split('?')[0]}")
        except urllib.error.HTTPError as e:
            print(f"  [WARN {e.code}] {url.split('?')[0]}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync local assets and deploy personal_web_build.")
    parser.add_argument("--check", action="store_true", help="Read-only SHA-256 check without copying or building.")
    parser.add_argument("--build-only", action="store_true", help="Sync changed assets and build Jekyll without pushing.")
    parser.add_argument("--yes", action="store_true", help="Skip interactive confirmation before commit & push.")
    parser.add_argument("--only", action="append", help="Comma-separated mapping IDs to inspect/sync (can be repeated).")
    parser.add_argument("--force", action="store_true", help="Build and deploy even if all selected assets are IN_SYNC and repo is clean.")
    parser.add_argument("-m", "--message", help="Custom git commit message.")
    args = parser.parse_args()

    if not MANIFEST_PATH.exists():
        print(f"Missing manifest: {MANIFEST_PATH}", file=sys.stderr)
        return 1

    manifest = yaml.safe_load(MANIFEST_PATH.read_text(encoding="utf-8"))
    only_ids: set[str] | None = None
    if args.only:
        requested = [mid.strip() for raw in args.only for mid in raw.split(",") if mid.strip()]
        known_ids = {item.get("id") for item in manifest.get("mappings", [])}
        unknown = [mid for mid in requested if mid not in known_ids]
        if unknown:
            print(
                f"Unknown mapping ID(s): {', '.join(unknown)}. Known: {', '.join(sorted(k for k in known_ids if k))}",
                file=sys.stderr,
            )
            return 1
        only_ids = set(requested)

    rows, dirty = inspect_manifest(manifest, only_ids)
    print_status(rows, dirty)

    invalid = [r for r in rows if r["status"] == "INVALID_SRC"]
    if invalid:
        print("\nAborting: one or more source files failed validation.", file=sys.stderr)
        return 1

    if args.check:
        return 0

    has_asset_changes = any(r["status"] == "CHANGED" for r in rows)
    if not has_asset_changes and not dirty and not args.force:
        print("\nAll selected assets are IN_SYNC and repo is clean. Skipping build and push.")
        return 0

    synced_ids = apply_sync(rows)
    build_jekyll()

    if args.build_only:
        print("\nBuild complete (--build-only). No git push performed.")
        return 0

    if not args.yes:
        ans = input("\nProceed to commit & push to main and gh-pages? [y/N]: ").strip().lower()
        if ans not in ("y", "yes"):
            print("Stopped before git commit/push.")
            return 0

    deploy_branches(manifest, synced_ids, args.message)
    verify_live(manifest, only_ids)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
