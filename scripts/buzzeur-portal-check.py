"""Run BUZZEUR's private portal handshake on the GitHub-hosted runner."""
import base64
from datetime import datetime, timezone
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import urllib.request

from buzzeur_drafts import generate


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


def record(client, hour, version, origin, stage, detail):
    data = dict(origin=origin, stage=stage, detail=detail, plans=[], settingsVersion=version)
    response = send(client, 'report', data=data)
    candidates = [response] + [v for v in response.values() if isinstance(v, dict)]
    receipt = next((v for v in candidates if all(v.get(k) == val for k, val in data.items())
                    and v.get('hour') == hour and v.get('id') and v.get('updatedAt')), None)
    if receipt is None:
        raise RuntimeError('No matching persisted portal receipt in response')
    print(f"Receipt {receipt['id']} at {receipt['updatedAt']}: {stage}", flush=True)


def scheduled_delivery(client, hour, config):
    version = config['settings']['version']
    settings = config['settings']['value']
    path = Path('buzzeur-newswire', hour, 'edition.json')
    if not settings['enabled'] or not config['due']:
        record(client, hour, version, 'automation', 'skipped', 'Livraison en pause ou hors créneau.')
        return
    if not path.exists():
        if os.environ.get('BUZZEUR_DRAFTS_ENABLED') == 'true':
            record(client, hour, version, 'automation', 'researching', 'Recherche de sources pour un brouillon BUZZEUR.')
            try:
                draft = generate(settings)
            except Exception:
                record(client, hour, version, 'automation', 'blocked', 'Recherche ou rédaction interrompue. Voir le journal GitHub Actions.')
                raise
            if draft:
                detail = f"Brouillon à réviser : {draft['title'][:150]}. Référence dans le projet OpenAI : {draft['reference']}."
                record(client, hour, version, 'automation', 'completed', detail)
            else:
                record(client, hour, version, 'automation', 'skipped', 'Aucun sujet récent suffisamment étayé.')
            return
        record(client, hour, version, 'automation', 'skipped', 'Aucune édition BUZZEUR approuvée pour cette heure.')
        return
    manifest = json.loads(path.read_text(encoding='utf-8'))
    articles = manifest.get('articles')
    if (manifest.get('hour') != hour or not isinstance(articles, list)
            or not 1 <= len(articles) <= settings['maxArticles']):
        record(client, hour, version, 'automation', 'blocked', 'Manifeste incompatible avec le créneau ou le plafond du portail.')
        raise ValueError('Invalid approved edition')
    record(client, hour, version, 'automation', 'publishing', 'Livraison de l’édition BUZZEUR approuvée.')
    with tempfile.TemporaryDirectory() as directory:
        report_path = Path(directory, 'report.json')
        result = subprocess.run([sys.executable, 'scripts/publish-buzzeur.py', hour, '--report', str(report_path)],
                                env={}, check=False)
        if result.returncode or not report_path.exists():
            record(client, hour, version, 'automation', 'blocked', 'Échec de livraison ou de vérification. Consulter le journal GitHub Actions.')
            raise RuntimeError('BUZZEUR publisher failed')
        report = json.loads(report_path.read_text())
        if report.get('paused'):
            record(client, hour, version, 'automation', 'skipped', 'Livraison interrompue par la pause du portail.')
            return
        if report.get('verifiedPublic') != len(articles) or report.get('errors'):
            record(client, hour, version, 'automation', 'blocked', 'Vérification des reçus de livraison incomplète.')
            raise RuntimeError('Incomplete publication receipts')
        detail = (f"Édition vérifiée. Nouvelles publications : {report['newlyPublished']}. "
                  f"Déjà enregistrées : {report['recorded']}. Doublons : {report['duplicates']}.")
        record(client, hour, version, 'automation', 'completed', detail)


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
            print(f"Settings version {version}, due={config['due']}", flush=True)
            if os.environ['GITHUB_EVENT_NAME'] == 'schedule':
                scheduled_delivery(client, hour, config)
            elif os.environ['GITHUB_EVENT_NAME'] == 'workflow_dispatch' and os.environ.get('BUZZEUR_CHECK') == 'draft':
                if generate(settings['value'], test=True) is None:
                    raise RuntimeError('No suitable story: drafting test inconclusive')
                detail = f"Test de rédaction Actions {os.environ['GITHUB_RUN_ID']}. Recherche et brouillon multilingue vérifiés. Zéro article publié."
                record(client, hour, version, 'manual-check', 'completed', detail)
            else:
                detail = f"Contrôle GitHub Actions {os.environ['GITHUB_RUN_ID']}/{os.environ['GITHUB_RUN_ATTEMPT']}. Consignes lues. Zéro article."
                record(client, hour, version, 'manual-check', 'completed', detail)
        finally:
            client.stdin.write('{"action":"close"}\n')
            client.stdin.flush()
            if json.loads(client.stdout.readline()).get('event') != 'closed' or client.wait(timeout=10) != 0:
                raise RuntimeError('Portal client did not close cleanly')


if __name__ == '__main__':
    main()
