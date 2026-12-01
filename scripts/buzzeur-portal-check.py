"""Run BUZZEUR's private portal handshake on the GitHub-hosted runner."""
import base64
from datetime import datetime, timezone
import json
import os
import subprocess
import sys
import urllib.request


REPO = 'bv7k5ht77g-hue/BYRVOX'


def register(proof):
    document = proof['document']
    path = f"buzzeur-newswire/agent-access/{document['hour']}/{document['sha256']}.json"
    if proof['event'] != 'access-proof' or path != proof['path']:
        raise ValueError('Unexpected public proof path')
    body = json.dumps(document, indent=2).encode()
    payload = {'branch': 'main', 'message': 'BUZZEUR: authorize portal session',
               'content': base64.b64encode(body).decode()}
    request = urllib.request.Request(
        f'https://api.github.com/repos/{REPO}/contents/{path}',
        data=json.dumps(payload).encode(), method='PUT',
        headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                 'Content-Type': 'application/json', 'User-Agent': 'BUZZEUR-Actions'})
    with urllib.request.urlopen(request, timeout=30) as response:
        commit = json.load(response)['commit']['sha']
    print('Proof commit:', commit, flush=True)


def send(client, action, **fields):
    client.stdin.write(json.dumps({'action': action, **fields}) + '\n')
    client.stdin.flush()
    answer = json.loads(client.stdout.readline())
    if not answer.get('ok'):
        raise RuntimeError(f"{action} failed (HTTP {answer.get('status', 'unavailable')})")
    print(f"{action}: HTTP {answer['status']}", flush=True)
    return answer['data']


def main():
    hour = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H')
    if os.environ['GITHUB_REPOSITORY'] != REPO or os.environ['GITHUB_REF'] != 'refs/heads/main':
        raise SystemExit('This check requires the BUZZEUR repository on main.')
    with subprocess.Popen(
        [sys.executable, 'scripts/byrvox-agent-session.py', '--media', 'buzzeur', '--hour', hour,
         '--origin', 'https://byrvox.today'], env={}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        text=True, encoding='utf-8',
    ) as client:
        try:
            register(json.loads(client.stdout.readline()))
            config = send(client, 'config')
            settings = config['settings']
            version = settings['version']
            if not isinstance(settings['value'].get('enabled'), bool) or not isinstance(config['due'], bool):
                raise ValueError('Incomplete private configuration')
            detail = f"Contrôle GitHub Actions {os.environ['GITHUB_RUN_ID']}/{os.environ['GITHUB_RUN_ATTEMPT']}. Consignes lues. Zéro article."
            origin = 'manual-check'
            data = dict(origin=origin, stage='completed', detail=detail, plans=[], settingsVersion=version)
            response = send(client, 'report', data=data)
            candidates = [response] + [v for v in response.values() if isinstance(v, dict)]
            receipt = next((v for v in candidates if all(v.get(k) == val for k, val in data.items())
                            and v.get('hour') == hour and v.get('id') and v.get('updatedAt')), None)
            if receipt is None:
                raise RuntimeError('No matching persisted portal receipt in response')
            print(f"Settings version {version}, due={config['due']}. Receipt {receipt['id']} at {receipt['updatedAt']}.")
        finally:
            client.stdin.write('{"action":"close"}\n')
            client.stdin.flush()
            client.stdin.close()


if __name__ == '__main__':
    main()
