"""Rules the API and the worker both apply before touching a repository."""

import re
from datetime import datetime, timedelta
from urllib.parse import urlsplit

from sqlalchemy import ColumnElement, func

from shared.db import Sweep, SweepStatus

TASK_NAME = "workers.tasks.sweeps.run_sweep"
VERSIONS_TASK_NAME = "workers.tasks.versions.list_versions"
BRANCHES_TASK_NAME = "workers.tasks.versions.look_up_branches"
# A list asked for longer ago than this is not coming.
LISTING_LIFETIME = timedelta(minutes=2)
# What Git itself refuses in a branch or tag name, plus a leading dash.
_BAD_VERSION = re.compile(r"^[-/.]|\.\.|@\{|//|[\x00-\x20\x7f~^:?*\[\\]|[/.]$|\.lock$")
# Only public hosts we know. A connected account is needed before this can widen.
REPOSITORY_HOSTS = ("github.com", "gitlab.com", "bitbucket.org")
# A Sweep that has not ended by now never will.
SWEEP_LIFETIME = timedelta(minutes=60)
_PATH = re.compile(r"(/[A-Za-z0-9_][A-Za-z0-9_.-]*){2,6}")


def valid_version(name: str) -> bool:
    return 0 < len(name) <= 200 and not _BAD_VERSION.search(name)


def clone_url(target: str) -> str | None:
    """The address to fetch, or None when this repository cannot be scanned yet."""
    url = urlsplit(target)
    if url.scheme != "https" or url.netloc not in REPOSITORY_HOSTS or url.query or url.fragment:
        return None
    path = url.path.rstrip("/").removesuffix(".git")
    if not _PATH.fullmatch(path) or ".." in path:
        return None
    return f"https://{url.netloc}{path}.git"


def is_active(now: datetime) -> ColumnElement[bool]:
    """The database form of the same rule."""
    return Sweep.status.in_((SweepStatus.QUEUED, SweepStatus.RUNNING)) & (
        func.coalesce(Sweep.started_at, Sweep.created_at) > now - SWEEP_LIFETIME
    )


def sweep_state(sweep: Sweep, now: datetime) -> SweepStatus:
    """A Sweep whose worker died is shown and counted as failed."""
    waiting = sweep.status in (SweepStatus.QUEUED, SweepStatus.RUNNING)
    # A running Sweep is timed from when it started, however long it waited.
    since = sweep.started_at or sweep.created_at
    if waiting and now - since > SWEEP_LIFETIME:
        return SweepStatus.FAILED
    return sweep.status
