"""Minimal OAuth usage client with endpoint and documented status-line caches.

The undocumented endpoint is rate limited: reuse answers for five minutes by default,
make at most one live request, then accept either cache for up to an hour.
No retries, polling, or token refresh. All HTTP goes through ``_get_json``.
"""

import http.client
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import __version__
from .auth import config_dir, resolve_token
from .report import shape

URL = "https://api.anthropic.com/api/oauth/usage"
FRESH = 300
MIN_FRESH = 30
MAX_AGE = 3600


def write_cache(path, data):
    """Replace a cache atomically, never exposing a partially written JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                      prefix=path.name + '.', suffix='.tmp', delete=False)
    try:
        with tmp:
            json.dump(data, tmp)
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # urllib otherwise forwards the Authorization header to redirect targets.
        return None


def _get_json(url, headers, timeout):
    request = urllib.request.Request(url, headers=headers)
    opener = urllib.request.build_opener(_NoRedirect())
    with opener.open(request, timeout=timeout) as response:
        return json.load(response)


def from_endpoint(config, verbose=False):
    headers = {
        'Authorization': 'Bearer ' + resolve_token(config, verbose=verbose),
        'anthropic-beta': 'oauth-2025-04-20',
        'Accept': 'application/json',
        'User-Agent': f'claude-usage/{__version__}',
    }
    try:
        data = _get_json(URL, headers, 15)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'HTTP {exc.code} from {URL}') from None
    except (OSError, http.client.HTTPException):
        raise RuntimeError(f'could not reach {URL}') from None
    except (ValueError, TypeError):
        # A rejected HTTP header can appear verbatim in the library exception.
        raise RuntimeError(f'invalid request or JSON response from {URL}') from None
    out = shape(data, 'endpoint')
    write_cache(Path(config) / 'last-usage.json', data)
    return out


def from_last(config, max_age):
    path = Path(config) / 'last-usage.json'
    try:
        age = time.time() - path.stat().st_mtime
        if age >= max_age:
            raise RuntimeError(f'last endpoint answer is {int(age // 60)} min old')
        with path.open(encoding='utf-8') as stream:
            data = json.load(stream)
    except FileNotFoundError:
        raise RuntimeError('no saved endpoint answer yet') from None
    source = f'endpoint, {int(age // 60)} min ago' if age >= 60 else 'endpoint'
    return shape(data, source)


def from_cache(config):
    path = Path(config) / 'last-statusline.json'
    try:
        age = time.time() - path.stat().st_mtime
        if age >= MAX_AGE:
            raise RuntimeError(f'status-line cache is {int(age // 60)} min old')
        with path.open(encoding='utf-8') as stream:
            data = json.load(stream)
    except FileNotFoundError:
        raise RuntimeError(
            'no status-line cache yet (is the status line set to `claude-usage --statusline`?)'
        ) from None
    if not isinstance(data, dict) or not data.get('rate_limits'):
        raise RuntimeError('status-line cache has no rate_limits (Pro/Max only, after the first reply)')
    return shape(data, f'status line, {int(age // 60)} min ago')


def from_live_statusline(config, fresh):
    config = Path(config)
    try:
        status_mtime = (config / 'last-statusline.json').stat().st_mtime
    except FileNotFoundError:
        raise RuntimeError('status-line cache not fresh') from None
    try:
        endpoint_mtime = (config / 'last-usage.json').stat().st_mtime
    except FileNotFoundError:
        endpoint_mtime = None
    if (time.time() - status_mtime >= fresh or
            (endpoint_mtime is not None and status_mtime <= endpoint_mtime)):
        raise RuntimeError('status-line cache not fresh')
    return from_cache(config)


def usage(config=None, verbose=False, fresh=FRESH, live=False):
    """Return the first available source or raise its distinct failure reasons."""
    config = Path(config) if config is not None else config_dir()
    errors = []
    fresh = max(MIN_FRESH, min(fresh, MAX_AGE))
    sources = (lambda: from_last(config, fresh),
               lambda: from_endpoint(config, verbose=verbose),
               lambda: from_last(config, MAX_AGE),
               lambda: from_cache(config))
    if live:
        sources = (lambda: from_live_statusline(config, fresh),) + sources
    for index, source in enumerate(sources):
        try:
            out = source()
        except (RuntimeError, OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
            if (not live or index > 0) and str(exc) not in errors:
                errors.append(str(exc))
        else:
            if verbose:
                print('usage: ' + out['source'], file=sys.stderr)
            return out
    raise RuntimeError('; '.join(errors))
