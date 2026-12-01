"""Validate the BUZZEUR clock and run its diagnostic or authorized edition."""
import json
import re
import time
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from buzzeur_portal_session import PortalError, PortalSession, REPO


# Keep a commissioned clock event replayable against the current owner-approved main.
EDITION_MODE = 'publication'
# Each candidate's eight active language versions are checked during drafting,
# approval and public readback. No retired-language preparation gate is needed.
# Keep this empty only while the active editorial gates remain mandatory.
EDITORIAL_BLOCKER = ''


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


def preflight(hour):
    from buzzeur_production import record_blocked
    from buzzeur_approval import ApprovalError, existing_edition
    from buzzeur_run_report import save_report
    try:
        with PortalSession(hour) as session:
            for _ in range(3):
                config = session.config()
                version = config['settings']['version']
                eligible = config['due'] and config['settings']['value']['enabled']
                approved = eligible and existing_edition(hour) is not None
                commissioned = eligible and (Path(__file__).resolve().parents[1] /
                    'buzzeur-newswire' / hour / 'commissioned-article.json').is_file()
                if eligible and (not EDITORIAL_BLOCKER or approved):
                    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
                        print('edition_needed=true', file=output)
                        print('drafting_needed=' + ('false' if (approved or commissioned) else 'true'), file=output)
                    print(json.dumps({'mode': 'eligibility', 'hour': hour, 'due': True, 'version': version}))
                    return
                status = 'blocked' if eligible else 'skipped'
                obstacles = [EDITORIAL_BLOCKER] if eligible else []
                detail = ('Publication bloquée : ' + EDITORIAL_BLOCKER + '. Zéro sujet.' if eligible
                          else 'Créneau inactif ou agent en pause. Zéro sujet.')
                try:
                    receipt = session.report(version, 'automation', status, detail, [])
                except PortalError as exc:
                    if exc.status == 409:
                        continue
                    raise
                saved = save_report(hour, status, {'selected': 0}, [], obstacles, [])
                print(json.dumps({'mode':'edition', 'status':status, 'hour':hour, 'due':config['due'],
                                  'receipt':receipt, 'counts':saved['counts'], 'obstacles':obstacles}))
                if status == 'blocked':
                    raise SystemExit(1)
                return
            raise PortalError('settings_version_unstable')
    except (PortalError, ApprovalError) as exc:
        print(json.dumps({'mode': 'edition', **record_blocked(hour, exc)}))
        raise SystemExit(1) from None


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
    publication = bool(clock) and EDITION_MODE == 'publication'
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
    phase = os.environ.get('BUZZEUR_PHASE')
    if phase == 'preflight':
        return preflight(hour)
    from buzzeur_production import run, record_blocked
    if phase == 'preparation_failure':
        print(json.dumps({'mode':'edition', **record_blocked(hour, PortalError('editorial_runtime_setup_failed'))}))
        raise SystemExit(1)
    if phase != 'edition':
        raise PortalError('invalid_edition_phase')
    summary = None
    try:
        with PortalSession(hour) as session:
            summary = run(hour, session, generation_blocker=EDITORIAL_BLOCKER)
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
