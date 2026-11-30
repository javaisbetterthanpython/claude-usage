"""Turn endpoint and status-line payloads into compact usage reports."""

from datetime import datetime, timezone

MENUBAR_WARN = 70
MENUBAR_CRIT = 90


def shape(data, source):
    """Normalize usage windows and retain the untouched payload for JSON output."""
    if not isinstance(data, dict):
        raise ValueError("usage data is not a JSON object")
    out = {"source": source, "raw": data}
    status = source.startswith("status line")
    windows = (data.get("rate_limits") or {}) if status else data
    keys = ["seven_day"] + sorted(key for key, value in windows.items()
                                   if key.startswith("seven_day_") and isinstance(value, dict)
                                   and ("utilization" in value or "used_percentage" in value))
    if isinstance(windows.get("five_hour"), dict):
        keys.insert(0, "five_hour")
    for key in keys:
        window = windows.get(key) or {}
        reset = window.get("resets_at")
        if status and reset is not None:
            reset = datetime.fromtimestamp(reset, timezone.utc).isoformat()
        used = window.get("used_percentage" if status else "utilization")
        out[key] = {"utilization": float(used) if used is not None else None,
                    "resets_at": reset}
    return out


def usage_windows(usage):
    """Yield normalized usage windows in display order."""
    return ((key, window) for key, window in usage.items()
            if key in ("five_hour", "seven_day") or key.startswith("seven_day_"))


def peak(usage):
    return max((window['utilization'] for _, window in weekly_windows(usage)
                if window['utilization'] is not None), default=None)


def window_label(key, short=False):
    if key == "five_hour":
        return "5h" if short else "5-hour"
    label = "7d" if short else "7-day"
    suffix = key[len("seven_day"):].strip("_").replace("_", " ")
    return f"{label} {suffix}" if suffix else label


def warning_reached(usage, threshold):
<<<<<<< Updated upstream
    """Check normalized windows and the endpoint's session and weekly limits."""
    values = [window['utilization'] for _, window in usage_windows(usage)]
    values.extend(limit.get('percent') for limit in usage['raw'].get('limits') or []
                  if limit.get('group') in ('session', 'weekly') or limit.get('kind') == 'session'
                  or limit.get('kind', '').startswith('weekly_'))
=======
    """Check weekly windows, per-model weekly caps, and spend."""
    values = [window['utilization'] for _, window in weekly_windows(usage)]
    values.extend(limit.get('percent') for limit in usage['raw'].get('limits') or []
                  if limit.get('group') == 'weekly' or limit.get('kind', '').startswith('weekly_'))
    spending = spend(usage)
    if spending is not None:
        values.append(spending['percent'])
>>>>>>> Stashed changes
    return any(value is not None and float(value) >= threshold for value in values)


def when(iso):
    if not iso:
        return "reset time unknown"
    t = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone()
    now = datetime.now(t.tzinfo)
    mins = max(0, int((t - now).total_seconds() // 60))
    h, m = divmod(mins, 60)
    span = f"{h}h{m:02d}m" if h else f"{m}m"
    day = "" if t.date() == now.date() else t.strftime("%a ")
    return f"resets {day}{t:%H:%M} (in {span})"


def pct(window):
    used = window.get("utilization")
    return "?" if used is None else f"{used:.0f}%"


<<<<<<< Updated upstream
def render_plain(usage):
    out = []
    for key, window in usage_windows(usage):
        out.append(f"{window_label(key)}: {pct(window)} used, {when(window['resets_at'])}")
=======
def _money(amount, currency, places):
    if not isinstance(currency, str) or not currency:
        raise ValueError('missing currency')
    text = f'{amount / 10**places:,.2f}'
    return f'${text}' if currency == 'USD' else f'{text} {currency}'


def spend(usage):
    try:
        raw = usage['raw']
        data = raw.get('spend')
        limit = None
        if isinstance(data, dict) and data.get('enabled') and isinstance(data.get('used'), dict):
            amount = data['used']
            currency = amount['currency']
            used = _money(amount['amount_minor'], currency, amount.get('exponent', 2))
            ceiling = data.get('limit')
            if not isinstance(ceiling, dict) or 'amount_minor' not in ceiling:
                ceiling = data.get('cap')
            if isinstance(ceiling, dict) and 'amount_minor' in ceiling:
                limit = _money(ceiling['amount_minor'], currency, ceiling.get('exponent', 2))
            percent = data.get('percent')
        else:
            data = raw.get('extra_usage')
            if not data or not data.get('is_enabled') or data.get('used_credits') is None:
                return None
            currency, places = data['currency'], data.get('decimal_places', 2)
            used = _money(data['used_credits'], currency, places)
            if data.get('monthly_limit') is not None:
                limit = _money(data['monthly_limit'], currency, places)
            percent = data.get('utilization')
        return {'used': used, 'limit': limit,
                'percent': float(percent) if limit is not None and percent is not None else None}
    except (KeyError, TypeError, ValueError, AttributeError, ArithmeticError):
        return None


def _spend_title(spending):
    used, limit = spending['used'], spending['limit']
    return f'{used} / {limit}' if limit is not None else used


def spend_line(usage):
    spending = spend(usage)
    if spending is None:
        return None
    used, limit, percent = spending['used'], spending['limit'], spending['percent']
    if limit is None:
        return f'Spend: {used} (no limit)'
    suffix = f' ({percent:.0f}%)' if percent is not None else ''
    return f'Spend: {used} of {limit}{suffix}'


def _report_rows(usage):
    spending = spend_line(usage)
    for key, window in weekly_windows(usage):
        if spending is None or window['utilization'] is not None:
            yield f"{window_label(key)}: {pct(window)} used, {when(window['resets_at'])}"
    if spending is not None:
        yield spending


def render_plain(usage):
    out = list(_report_rows(usage))
>>>>>>> Stashed changes
    if usage['source'] != 'endpoint':
        out.append(f"(from the {usage['source']})")
    return '\n'.join(out)


def _weekly_parts(usage):
    return [f'{window_label(key, short=True)} {pct(window)}' for key, window in weekly_windows(usage)
            if window['utilization'] is not None]


def render_short(usage):
    """Render the same compact line for ``--format short`` and ``--statusline``."""
    model = (usage['raw'].get('model') or {}).get('display_name')
<<<<<<< Updated upstream
    parts = [model] if model else []
    for key, window in usage_windows(usage):
        if window['utilization'] is not None:
            parts.append(f"{window_label(key, short=True)} {pct(window)}")
    return ' · '.join(parts)
=======
    parts = _weekly_parts(usage)
    if not parts:
        spending = spend(usage)
        if spending is not None:
            parts.append(_spend_title(spending))
    return ' · '.join(([model] if model else []) + parts)


def _menubar_escape(line):
    line = line.replace('|', '/').replace('\r', ' ').replace('\n', ' ')
    return '- ' + line[1:] if line.startswith('-') else line


def render_menubar(usage, warn=MENUBAR_WARN, crit=MENUBAR_CRIT):
    title = ' · '.join(_weekly_parts(usage))
    percent = peak(usage)
    if not title:
        spending = spend(usage)
        if spending is not None:
            title, percent = _spend_title(spending), spending['percent']
    icon = ' | sfimage=gauge.with.dots.needle.50percent'
    if percent is not None:
        if percent >= crit:
            icon += ' color=#FF453A'
        elif percent >= warn:
            icon += ' color=#FF9F0A'
    out = [_menubar_escape(title or 'Claude ?') + icon, '---']
    out.extend(_menubar_escape(row) for row in _report_rows(usage))
    for limit in usage['raw'].get('limits') or []:
        model = ((limit.get('scope') or {}).get('model') or {}).get('display_name')
        if model:
            percent = pct({'utilization': limit.get('percent')})
            out.append(_menubar_escape(f"{limit.get('kind', '?')} ({model}): {percent}"))
    out.append(_menubar_escape(f"Source: {usage['source']}") + ' | size=11')
    return '\n'.join(out)


def render_menubar_error(message):
    return 'Claude ⚠ | sfimage=exclamationmark.triangle color=#FF9F0A\n---\n' + _menubar_escape(message)
>>>>>>> Stashed changes


def render_limits(usage):
    """Render per-limit detail and the weekly surface split, when available."""
    if usage['source'].startswith('status line'):
        return '(details not available from the status-line source)'
    raw = usage['raw']
    out = []
    limits = raw.get('limits') or []
    if limits:
        out.append('%-16s %7s  %-10s %-7s %-12s %s' %
                   ('kind', 'percent', 'severity', 'active', 'model', 'reset'))
        out.append('-' * 78)
        for limit in limits:
            model = ((limit.get('scope') or {}).get('model') or {}).get('display_name', '')
            out.append('%-16s %7s  %-10s %-7s %-12s %s' % (
                limit.get('kind', '?'), pct({'utilization': limit.get('percent')}),
                limit.get('severity', '?'), 'active' if limit.get('is_active') else '',
                model, when(limit.get('resets_at')),
            ))
    rows = (raw.get('seven_day_breakdown') or {}).get('rows') or []
    if rows:
        out.append(', '.join('%s %s' % (row.get('display_name', row.get('key', '?')),
                                      pct({'utilization': row.get('percent')}))
                             for row in sorted(rows, key=lambda row: -(row.get('percent') or 0))))
    return '\n'.join(out)
