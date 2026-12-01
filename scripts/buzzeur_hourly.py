"""Run a BUZZEUR portal diagnostic on the hourly publishing runner."""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from buzzeur_portal_session import PortalError, PortalSession, REPO


def scheduled_hour():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    run_url = f"https://api.github.com/repos/{REPO}/actions/runs/{int(os.environ['GITHUB_RUN_ID'])}"
    request = Request(run_url, headers={'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'],
                                       'User-Agent': 'BUZZEUR-hourly'})
    with urlopen(request, timeout=20) as response:
        created = datetime.fromisoformat(json.load(response)['created_at'].replace('Z', '+00:00'))
    if os.environ['GITHUB_EVENT_NAME'] == 'schedule':
        # Each trigger names its local hour, so a delayed start or retry keeps the intended slot.
        hour = int(event['schedule'].split()[1])
        zone = ZoneInfo('America/Toronto')
        slot = created.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
        for back in range(25):
            candidate = slot - timedelta(hours=back)
            if candidate.astimezone(zone).hour == hour:
                return candidate.strftime('%Y-%m-%dT%H')
        raise PortalError('scheduled_hour_unresolved')
    return created.astimezone(timezone.utc).strftime('%Y-%m-%dT%H')


def main():
    hour = scheduled_hour()
    with PortalSession(hour) as session:
        result = session.diagnostic()
    print(json.dumps({'mode': 'diagnostic', 'sessionClosed': True, 'articles': 0,
                      'manifests': 0, 'deliveryRequests': 0, **result}, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except PortalError as error:
        raise SystemExit(str(error)) from None
