"""Run a BUZZEUR portal diagnostic on the hourly publishing runner."""
import json
import re
import time
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from buzzeur_portal_session import PortalError, PortalSession, REPO


def scheduled_hour():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    if os.environ['GITHUB_EVENT_NAME'] == 'push':
        title = event['head_commit']['message'].splitlines()[0]
        if title.startswith('BUZZEUR clock '):
            match = re.fullmatch(r'BUZZEUR clock (\d{4}-\d{2}-\d{2}T\d{2})', title)
            if not match:
                raise PortalError('invalid_scheduled_clock_signal')
            hour = match[1]
            slot = datetime.strptime(hour, '%Y-%m-%dT%H').replace(tzinfo=timezone.utc)
            wait = (slot - datetime.now(timezone.utc)).total_seconds()
            if wait > 900 or wait < -72 * 3600:
                raise PortalError('scheduled_hour_outside_delivery_window')
            if wait > 0:
                time.sleep(wait)
            return hour
    run_url = f"https://api.github.com/repos/{REPO}/actions/runs/{int(os.environ['GITHUB_RUN_ID'])}"
    request = Request(run_url, headers={'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'],
                                       'User-Agent': 'BUZZEUR-hourly'})
    with urlopen(request, timeout=20) as response:
        created = datetime.fromisoformat(json.load(response)['created_at'].replace('Z', '+00:00'))
    return created.astimezone(timezone.utc).strftime('%Y-%m-%dT%H')


def main():
    # The only editorial entry point is the scheduler's exact empty clock commit.
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    clock = os.environ['GITHUB_EVENT_NAME'] == 'push' and re.fullmatch(
        r'BUZZEUR clock \d{4}-\d{2}-\d{2}T\d{2}', event.get('head_commit', {}).get('message', ''))
    if clock:
        touched = event['head_commit']
        if any(touched.get(key) for key in ('added', 'removed', 'modified')):
            raise PortalError('clock_commit_must_be_empty')
    hour = scheduled_hour()
    publication = bool(clock) and os.environ.get('BUZZEUR_EDITION_MODE') == 'publication'
    docs = Path(__file__).resolve().parents[1] / 'docs'
    for name in ('AGENT_BUZZEUR.md', 'EDITION_HORAIRE_BUZZEUR.md'):
        if not (docs / name).read_text(encoding='utf-8').strip():
            raise PortalError('editorial_protocol_unavailable')
    if not publication:
        with PortalSession(hour) as session:
            result = session.diagnostic()
        print(json.dumps({'mode': 'diagnostic', 'sessionClosed': True, 'articles': 0,
                          'manifests': 0, 'deliveryRequests': 0, **result}, ensure_ascii=False))
        return
    from buzzeur_production import run, record_blocked
    summary = None
    try:
        with PortalSession(hour) as session:
            summary = run(hour, session)
    except PortalError as exc:
        if summary is None:
            summary = record_blocked(hour, exc)
        else:
            summary['status'] = 'blocked'
            summary['obstacles'].append(exc.code)
        print(json.dumps({'mode': 'edition', **summary}, ensure_ascii=False))
        raise SystemExit(1) from None
    print(json.dumps({'mode': 'edition', 'sessionClosed': True, **summary}, ensure_ascii=False))
    if summary['status'] == 'blocked':
        raise SystemExit(1)


if __name__ == '__main__':
    try:
        main()
    except PortalError as error:
        raise SystemExit(str(error)) from None
