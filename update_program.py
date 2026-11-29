"""Apply the latest published release to an existing Git checkout."""

from http.client import HTTPException
import os
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4

from map_data import REPOSITORY, ROOT, read_release, version_number


REPOSITORY_URL = f"https://github.com/{REPOSITORY}.git"


def update_command_available(root: Path) -> bool:
    return (root / ".git").exists() and shutil.which("git") is not None


def git(root: Path, *args: str) -> str:
    command = subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True,
        encoding="utf-8", errors="replace", timeout=90,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    return command.stdout.strip()


def update_checkout(root: Path = ROOT) -> str:
    if not update_command_available(root):
        raise ValueError(f"An existing Git checkout and Git are required. See https://github.com/{REPOSITORY}/releases.")
    if Path(git(root, "rev-parse", "--show-toplevel")).resolve() != root.resolve():
        raise ValueError("Run the update from the project checkout.")
    if git(root, "branch", "--show-current") != "main":
        raise ValueError("Switch to the main branch to update.")
    if git(root, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("There are local changes in project files. Save them before updating.")

    tag = read_release().get("tag_name")
    if version_number(tag) is None:
        raise ValueError("The latest release does not have a supported version tag.")

    temporary_ref = f"refs/archival-analysis/update/{uuid4().hex}"
    try:
        git(root, "fetch", "--no-tags", "--no-write-fetch-head", "--no-recurse-submodules",
            REPOSITORY_URL, f"refs/tags/{tag}:{temporary_ref}")
        target = git(root, "rev-parse", f"{temporary_ref}^{{commit}}")
    finally:
        git(root, "update-ref", "-d", temporary_ref)
    previous = git(root, "rev-parse", "HEAD")
    git(root, "merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", target)
    if git(root, "rev-parse", "HEAD") == previous:
        return f"This installation already contains {tag}."
    if git(root, "diff", "--name-only", previous, "HEAD", "--", "requirements.txt"):
        return (f"Updated to {tag}. Refresh dependencies in the Python environment used by "
                "the project with python -m pip install -r requirements.txt.")
    return f"Updated to {tag}. Start the analysis again."


def main() -> int:
    try:
        print(update_checkout())
    except subprocess.CalledProcessError as error:
        print(f"Update stopped. Git reported: {error.stderr.strip()}")
        return 1
    except (OSError, ValueError, HTTPException, subprocess.TimeoutExpired) as error:
        print(f"Update stopped. {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
