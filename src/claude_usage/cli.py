"""Command-line entry point for claude-usage."""

import argparse
import json
import sys

from . import __version__
<<<<<<< Updated upstream
from .api import usage, write_cache
from .auth import config_dir, resolve_plan
from .report import render_limits, render_plain, render_short, shape, warning_reached
=======
from .api import FRESH, MAX_AGE, MIN_FRESH, usage, write_cache
from .auth import config_dir
from .report import (render_limits, render_menubar, render_menubar_error, render_plain,
                     render_short, shape, warning_reached)
>>>>>>> Stashed changes


def build_parser():
    p = argparse.ArgumentParser(
        prog='claude-usage',
        description="Show Claude subscription rate limits, including the 5-hour window when available.",
    )
    p.add_argument('--json', action='store_const', dest='format', const='json',
                   help='print the raw usage JSON (alias for --format json)')
    p.add_argument('--warn', type=int, nargs='?', const=70, metavar='N',
<<<<<<< Updated upstream
                   help='check the 5-hour window (when your plan has one) and weekly limits, '
                        'exiting 1 at or above N%% (default 70)')
=======
                   help='exit 1 when any weekly limit or spend percentage is at or above N%% (default 70)')
>>>>>>> Stashed changes
    p.add_argument('--warn-7d', type=int, nargs='?', const=70, metavar='N',
                   help='exit 1 when the 7-day window is at or above N%% (default 70)')
    p.add_argument('--all', action='store_true',
                   help='add per-limit details and the weekly surface breakdown (plain format)')
    p.add_argument('--format', choices=('plain', 'json', 'short', 'menubar'), default='plain',
                   help='output format (default: plain)')
    p.add_argument('--max-age', type=int, metavar='SECONDS', default=FRESH,
                   help=f'fresh cache age in seconds (default {FRESH}, clamped to {MIN_FRESH}–{MAX_AGE})')
    p.add_argument('--live', action='store_true',
                   help='follow active Claude Code sessions without extra requests '
                        '(status-line rate_limits are Pro/Max only)')
    p.add_argument('--statusline', action='store_true', help=argparse.SUPPRESS)
    p.add_argument('-v', '--verbose', action='store_true',
                   help='log credential and usage sources and the plan to stderr')
    p.add_argument('-V', '--version', action='version', version='claude-usage %s' % __version__)
    return p


def statusline():
    """Cache Claude Code's stdin payload and print a line, silently on failure."""
    try:
        data = json.loads(sys.stdin.read())
        if not isinstance(data, dict):
            return 0
        write_cache(config_dir() / 'last-statusline.json', data)
        print(render_short(shape(data, 'status line, 0 min ago')))
    except (OSError, ValueError, TypeError, AttributeError, OverflowError):
        pass
    return 0


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.statusline:
        return statusline()
    try:
<<<<<<< Updated upstream
        out = usage(verbose=args.verbose)
        if args.verbose:
            plan = resolve_plan()
            if plan is not None:
                print('plan: ' + plan, file=sys.stderr)
=======
        out = usage(verbose=args.verbose, fresh=args.max_age, live=args.live)
>>>>>>> Stashed changes
        if args.format == 'json':
            json.dump(out['raw'], sys.stdout, indent=1)
            print()
        elif args.format == 'short':
            print(render_short(out))
        elif args.format == 'menubar':
            print(render_menubar(out))
        else:
            print(render_plain(out))
            if args.all:
                details = render_limits(out)
                if details:
                    print(details)
    except (RuntimeError, OSError, ValueError, TypeError, AttributeError, OverflowError) as exc:
        if args.format == 'menubar':
            print(render_menubar_error(str(exc)))
        print('claude-usage: ' + str(exc), file=sys.stderr)
        return 1
    if args.warn is not None and warning_reached(out, args.warn):
        return 1
    if args.warn_7d is not None and out['seven_day']['utilization'] is not None:
        if out['seven_day']['utilization'] >= args.warn_7d:
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
