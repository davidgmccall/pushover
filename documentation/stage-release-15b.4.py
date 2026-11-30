#!/usr/bin/env python3
"""Stage only reviewed release paths and scan raw Git index blobs; never commit or push."""
import argparse
import ast
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tempfile
# Fixed Git and scanner invocations, argument lists only; no shell.
import subprocess  # nosec B404

PROJECTS = [('PUSHOVER_REPO', 'bin/all/pushover', 'Pushover Python Utility', 'v1.0.1', 'v1.0.0', ['README.md', 'documentation/CHANGELOG.md', 'documentation/PUSHOVER-INTEGRATION-14g.md', 'documentation/REGRESSION-15a.14.md', 'documentation/REGRESSION-15a.4.md', 'documentation/RELEASE-15b.3.md', 'documentation/RELEASE-15b.4.md', 'documentation/RELEASE-PREPARATION-15b.1.md', 'documentation/prepare-release-15b.3.py', 'documentation/review-release-15b.1.bash', 'documentation/stage-release-15b.4.py', 'documentation/update-readme-15b.2.py', 'verify-projects-phase15a.14.bash']), ('FRAME_REPO', 'bin/all/picture-frame', 'Picture Frame', 'v1.0.2', 'v1.0.1', ['.gitleaksignore', 'CHANGELOG.md', 'README.md', 'documentation/CHANGELOG.md', 'documentation/PUSHOVER-INTEGRATION-14b.md', 'documentation/PUSHOVER-INTEGRATION-14c.md', 'documentation/RELEASE-15b.3.md', 'documentation/SECURITY-15a.10.md', 'documentation/SECURITY-15a.11.md', 'documentation/SECURITY-15a.12.md', 'documentation/SECURITY-15a.12a.md', 'documentation/SECURITY-15a.13.md', 'documentation/SECURITY-15a.6.md', 'documentation/SECURITY-15a.7.md', 'documentation/SECURITY-15a.8.md', 'documentation/SECURITY-15a.9.md', 'documentation/prepare-release-15b.3.py', 'documentation/update-readme-15b.2.py', 'openweather/client.py', 'picture-frame.py', 'pictureframe/application_lifecycle.py', 'pictureframe/log_paths.py', 'pictureframe/push_notifications.py', 'pictureframe/web_server.py', 'picturesDB5.py', 'tests/test_application_lifecycle.py', 'tests/test_database_branches.py', 'tests/test_database_queries.py', 'tests/test_database_utilities.py', 'tests/test_display_methods.py', 'tests/test_display_remaining.py', 'tests/test_display_startup.py', 'tests/test_display_weather_poll.py', 'tests/test_display_workers.py', 'tests/test_frame_remaining.py', 'tests/test_log_paths.py', 'tests/test_picture_messaging.py', 'tests/test_push_notifications.py', 'tests/test_pushover_integration.py', 'tests/test_unbuflogger.py', 'tests/test_weather_service.py', 'tests/test_web_server.py', 'unbuflogger/logger.py']), ('HOLIDAY_REPO', 'bin/pi/holiday_display', 'Holiday Display', '1.0.5', '0.1.0', ['.gitleaksignore', 'README.md', 'documentation/CHANGELOG.md', 'documentation/PUSHOVER-INTEGRATION-14e.md', 'documentation/PUSHOVER-INTEGRATION-14f.md', 'documentation/RELEASE-15b.3.md', 'documentation/SECURITY-15a.1.md', 'documentation/SECURITY-15a.12.md', 'documentation/SECURITY-15a.13.md', 'documentation/SECURITY-15a.2.md', 'documentation/SECURITY-15a.3.md', 'documentation/prepare-release-15b.3.py', 'documentation/update-readme-15b.2.py', 'global_vars/gvars.py', 'holiday_display.py', 'push_notifications.py', 'seasonal_scheduler.py', 'tests/controller_fixtures.py', 'tests/test_color_setters.py', 'tests/test_color_sync.py', 'tests/test_controller_dialog_queries.py', 'tests/test_controller_drawing_dispatch.py', 'tests/test_controller_editing_controls.py', 'tests/test_controller_element_creation.py', 'tests/test_controller_element_sync.py', 'tests/test_controller_file_menu.py', 'tests/test_controller_font_menu.py', 'tests/test_controller_image_video_menu.py', 'tests/test_controller_media_import.py', 'tests/test_controller_palette_list.py', 'tests/test_controller_playback_modes.py', 'tests/test_controller_playlist_file.py', 'tests/test_controller_playlist_operations.py', 'tests/test_controller_shape_tools.py', 'tests/test_controller_text_dialog.py', 'tests/test_controller_transition_menu.py', 'tests/test_controller_video_settings.py', 'tests/test_display_controller_decorator_navigation.py', 'tests/test_display_controller_file_selection.py', 'tests/test_display_controller_settings.py', 'tests/test_display_playback_navigation.py', 'tests/test_display_poll_undo.py', 'tests/test_font_preview.py', 'tests/test_holiday_entrypoint.py', 'tests/test_push_notifications.py', 'tests/test_pushover_integration.py', 'tests/test_seasonal_scheduler.py', 'transition/autumn_leaves.py', 'transition/falling_particles.py', 'transition/seasonal_particles.py', 'transition/snow.py'])]


def heading(message):
    print(f"\n\033[7m {message} \033[0m", flush=True)


def fail(message):
    raise RuntimeError(message)


def run(args, cwd, *, capture=True, stdout=None):
    # Executables are resolved once; no shell. Paths and arguments are discrete.
    return subprocess.run(args, cwd=cwd, check=True, stdout=subprocess.PIPE if capture else stdout).stdout  # nosec B603


def git(repo, *args, capture=True, stdout=None):
    return run([GIT, *args], repo, capture=capture, stdout=stdout)


def text(repo, *args):
    return git(repo, *args).decode("utf-8", "surrogateescape").strip()


def names(repo, *args):
    return {os.fsdecode(x) for x in git(repo, *args).split(b"\0") if x}


def read(repo, path):
    return (repo / path).read_text(encoding="utf-8")


def preflight(project):
    env, relative, title, tag, previous, paths = project
    repo = Path(os.environ.get(env, Path.home() / relative)).resolve(strict=True)
    heading(f"Preflight: {repo}")
    if Path(text(repo, "rev-parse", "--show-toplevel")).resolve() != repo:
        fail("Expected repository root")
    if text(repo, "branch", "--show-current") != "main":
        fail("Expected main branch; inspect before staging")
    for path in paths:
        f = repo / path
        if not f.is_file() or f.is_symlink() or f.resolve() != f:
            fail(f"Missing or unsafe release path: {path}")
    readme = read(repo, "README.md")
    if not readme.startswith(f"# {title}\n") or f"**Release candidate:** `{tag}` (not yet published)." not in readme:
        fail("Wrong repository or Phase 15b.3 README update not applied")
    version = tag.removeprefix("v")
    if f"## {version} (release candidate)" not in read(repo, "documentation/CHANGELOG.md"):
        fail("Phase 15b.3 changelog update not applied")
    if tag == "v1.0.2" and "## [1.0.2] - Pending release" not in read(repo, "CHANGELOG.md"):
        fail("Root changelog update not applied")
    if tag == "1.0.5":
        tree = ast.parse(read(repo, "holiday_display.py"))
        values = [n.value.value for n in tree.body if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "__version__" for t in n.targets)
                  and isinstance(n.value, ast.Constant)]
        if values != [version]:
            fail("Holiday Display application version mismatch")
    tags = set(text(repo, "tag", "--list").splitlines())
    if previous not in tags or tag in tags:
        fail("Unexpected local tags; inspect release version before staging")
    tracked = names(repo, "ls-files", "-z")
    visible = names(repo, "ls-files", "--others", "--exclude-standard", "-z")
    missing = set(paths) - tracked - visible
    if missing:
        fail("Ignored release files: " + ", ".join(sorted(missing)))
    staged = names(repo, "diff", "--cached", "--name-only", "--no-renames", "-z")
    unstaged = names(repo, "diff", "--name-only", "--no-renames", "-z")
    unexpected = (staged | unstaged | visible) - set(paths)
    if unexpected:
        fail("Unexpected changed or untracked paths (not staged): " + ", ".join(sorted(unexpected)))
    if staged & unstaged:
        fail("Partially staged files; review separately to preserve existing staged content: " + ", ".join(sorted(staged & unstaged)))
    git(repo, "diff", "--check", capture=False)
    git(repo, "diff", "--cached", "--check", capture=False)
    print(f"Approved paths: {len(paths)}; candidate {tag}", flush=True)
    return repo, paths


def scan_index(repo, snapshot):
    tree = text(repo, "write-tree")
    entries = git(repo, "ls-tree", "-r", "-z", tree).split(b"\0")
    for entry in entries:
        if not entry:
            continue
        meta, rawpath = entry.split(b"\t", 1)
        mode, kind, oid = meta.split()
        path = PurePosixPath(os.fsdecode(rawpath))
        if kind != b"blob" or path.is_absolute() or ".." in path.parts or ".git" in path.parts:
            fail(f"Unsupported Git tree entry: {path}")
        target = snapshot.joinpath(*path.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Raw blob content, not a checkout: no smudge filters, export-ignore or link traversal.
        with target.open("xb") as stream:
            git(repo, "cat-file", "blob", oid.decode("ascii"), capture=False, stdout=stream)
    heading(f"Gitleaks staged tree: {repo} ({tree})")
    run([GITLEAKS, "dir", "--redact=100", "--no-banner", str(snapshot)], snapshot, capture=False)
    if text(repo, "write-tree") != tree:
        fail("Index changed during scan; rerun before committing")
    print(f"PASS: scanned Git tree {tree}", flush=True)
    return tree


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", action="store_true", help="Stage allowlisted files after all preflight checks")
    args = parser.parse_args()
    os.environ["GIT_PAGER"] = os.environ["PAGER"] = "cat"
    os.umask(0o077)
    if os.environ.get("GIT_INDEX_FILE") or os.environ.get("GIT_DIR") or os.environ.get("GIT_WORK_TREE"):
        fail("Unset Git directory/index overrides before running")
    global GIT, GITLEAKS
    GIT = shutil.which("git")
    GITLEAKS = str(Path(os.environ.get("GITLEAKS", Path.home() / ".local/bin/gitleaks")).resolve())
    if GIT is None or not Path(GITLEAKS).is_file() or not os.access(GITLEAKS, os.X_OK):
        fail("Git or executable Gitleaks not found")
    approved = [preflight(project) for project in PROJECTS]
    if not args.stage:
        print("PASS: preflight only; use --stage to stage and scan.")
        return
    # Do not run concurrent Git writers while staging and scanning.
    trees = []
    for repo, paths in approved:
        heading(f"Stage approved paths: {repo}")
        git(repo, "--literal-pathspecs", "add", "--", *paths, capture=False)
        staged = names(repo, "diff", "--cached", "--name-only", "--no-renames", "-z")
        if staged - set(paths):
            fail("Unexpected staged paths; inspect index")
        git(repo, "diff", "--cached", "--check", capture=False)
        with tempfile.TemporaryDirectory(prefix="release-index-") as directory:
            trees.append((repo, scan_index(repo, Path(directory))))
        heading("Staged change summary")
        git(repo, "diff", "--cached", "--stat", capture=False)
        git(repo, "status", "--short", capture=False)
    for repo, tree in trees:
        if text(repo, "write-tree") != tree:
            fail(f"Index changed after scan: {repo}")
    heading("FINAL STAGING RESULT")
    print("PASS: approved paths staged; all three staged trees passed credential scans.")
    print("Review staged diffs and repeat final regression/security verification before committing.")
    print("No commit, tag or push performed.")

if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError, ValueError) as exc:
        # Do not print raw scanner output or source content here.
        print(f"FAIL: {exc}", file=sys.stderr)
        print("No commits were made. Any files already staged remain staged; inspect git status.", file=sys.stderr)
        sys.exit(1)
