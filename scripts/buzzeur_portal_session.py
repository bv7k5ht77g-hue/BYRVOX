"""Use the BUZZEUR portal through its official private-session client."""
import base64
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.request


REPO = 'bv7k5ht77g-hue/BYRVOX'
CLIENT = Path(__file__).with_name('byrvox-agent-session.py')
ORIGINS = ('https://byrvox.today', 'https://byrvox.noventra.ca',
           'https://byrvox.h2y4xnnm6g.chatgpt.site')


class PortalError(RuntimeError):
    """Only stable, non-sensitive diagnostics may be exposed by the caller."""

    def __init__(self, code, status=None):
        self.code = code
        self.status = status
        super().__init__(code if status is None else f'{code} (HTTP {status})')


def utcnow():
    return datetime.now(timezone.utc)


def timestamp(value, code):
    if not isinstance(value, str):
        raise PortalError(code)
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.utcoffset() is None:
            raise ValueError
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise PortalError(code) from None


def register_proof(proof, hour):
    doc = proof.get('document')
    if (proof.get('event') != 'access-proof' or not isinstance(doc, dict)
            or set(doc) != {'hour', 'sha256', 'issuedAt', 'expiresAt'}
            or doc['hour'] != hour or not isinstance(doc['sha256'], str)
            or not re.fullmatch(r'[0-9a-f]{64}', doc['sha256'])):
        raise PortalError('invalid_public_proof')
    issued = timestamp(doc['issuedAt'], 'invalid_public_proof')
    expires = timestamp(doc['expiresAt'], 'invalid_public_proof')
    path = f"buzzeur-newswire/agent-access/{hour}/{doc['sha256']}.json"
    if (proof.get('path') != path or expires - issued != timedelta(hours=2)
            or abs(issued - utcnow()) > timedelta(minutes=2)):
        raise PortalError('invalid_public_proof')

    token = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not token:
        raise PortalError('github_proof_token_unavailable')
    body = json.dumps(doc, ensure_ascii=False, indent=2).encode() + b'\n'
    payload = {'branch': 'main', 'message': f'Authorize BUZZEUR session for {hour} UTC',
               'content': base64.b64encode(body).decode('ascii')}
    request = urllib.request.Request(
        f'https://api.github.com/repos/{REPO}/contents/{path}',
        data=json.dumps(payload).encode(), method='PUT',
        headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json',
                 'User-Agent': 'BUZZEUR-Actions', 'Accept': 'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            result = json.load(response)
            if response.status != 201:
                raise PortalError('github_proof_create_failed', response.status)
    except urllib.error.HTTPError as exc:
        raise PortalError('github_proof_rejected', exc.code) from None
    except (OSError, ValueError):
        raise PortalError('github_proof_registration_failed') from None
    if not isinstance(result, dict) or not isinstance(result.get('commit'), dict):
        raise PortalError('invalid_github_proof_receipt')
    commit = result['commit'].get('sha')
    if not isinstance(commit, str) or not re.fullmatch('[0-9a-f]{40}', commit):
        raise PortalError('invalid_github_proof_receipt')
    return commit


def matched_plans(actual, expected):
    if not isinstance(actual, list) or len(actual) != len(expected):
        return False
    by_id = {p.get('id'): p for p in actual if isinstance(p, dict)}
    for plan in expected:
        observed = by_id.get(plan['id'], {})
        for field, wanted in plan.items():
            got = observed.get(field)
            if field == 'plannedFor' and wanted and got:
                if timestamp(got, 'invalid_plan_timestamp') != timestamp(wanted, 'invalid_plan_timestamp'):
                    return False
            elif got != wanted:
                return False
    return True


class PortalSession:
    def __init__(self, hour, origin=ORIGINS[0]):
        try:
            if not isinstance(hour, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}', hour):
                raise ValueError
            datetime.strptime(hour, '%Y-%m-%dT%H')
        except ValueError:
            raise PortalError('invalid_utc_hour') from None
        if origin not in ORIGINS:
            raise PortalError('invalid_portal_origin')
        self.hour = hour
        self.origin = origin
        self.client = None
        self.proof_commit = None

    def __enter__(self):
        if (os.environ.get('GITHUB_REPOSITORY') != REPO
                or os.environ.get('GITHUB_REF') != 'refs/heads/main'):
            raise PortalError('unexpected_repository_or_branch')
        self.client = subprocess.Popen(
            [sys.executable, str(CLIENT), '--media', 'buzzeur', '--hour', self.hour,
             '--origin', self.origin], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding='utf-8', env={})
        try:
            self.proof_commit = register_proof(self._read(), self.hour)
        except BaseException:
            self.__exit__(*sys.exc_info())
            raise
        return self

    def __exit__(self, exc_type, exc, traceback):
        if self.client is None:
            return
        try:
            self._write({'action': 'close'})
            if self._read().get('event') != 'closed' or self.client.wait(timeout=10) != 0:
                raise PortalError('portal_session_close_failed')
        except (PortalError, subprocess.TimeoutExpired):
            if exc_type is None:
                raise PortalError('portal_session_close_failed') from None
        finally:
            if self.client.poll() is None:
                self.client.kill()
            self.client.wait()
            self.client.stdin.close()
            self.client.stdout.close()
            self.client = None

    def _write(self, command):
        if self.client is None:
            raise PortalError('portal_session_closed')
        try:
            self.client.stdin.write(json.dumps(command, ensure_ascii=False) + '\n')
            self.client.stdin.flush()
        except (OSError, ValueError):
            raise PortalError('portal_session_write_failed') from None

    def _read(self):
        try:
            value = json.loads(self.client.stdout.readline())
            if not isinstance(value, dict):
                raise ValueError
            return value
        except (OSError, ValueError):
            raise PortalError('invalid_official_client_response') from None

    def _request(self, action, **fields):
        self._write({'action': action, **fields})
        message = self._read()
        status = message.get('status')
        if message.get('ok') is not True:
            if type(status) is int:
                raise PortalError(f'portal_{action}_rejected', status)
            error = str(message.get('error', '')).lower()
            if any(part in error for part in ('name or service not known', 'name resolution',
                   'nodename nor servname', 'getaddrinfo failed', 'no address associated')):
                raise PortalError(f'portal_{action}_dns_failed')
            if 'timed out' in error:
                raise PortalError(f'portal_{action}_timed_out')
            raise PortalError(f'portal_{action}_unavailable')
        result = message.get('data')
        if (message.get('action') != action or type(status) is not int
                or not 200 <= status < 300 or not isinstance(result, dict)):
            raise PortalError(f'invalid_portal_{action}_response')
        return result

    def config(self):
        result = self._request('config')
        settings = result.get('settings')
        if not isinstance(settings, dict) or type(settings.get('version')) is not int:
            raise PortalError('invalid_private_settings_version')
        value = settings.get('value')
        if (not isinstance(value, dict) or type(value.get('enabled')) is not bool
                or type(result.get('due')) is not bool
                or type(value.get('maxArticles')) is not int or not 1 <= value['maxArticles'] <= 15):
            raise PortalError('invalid_private_settings')
        return result

    def report(self, version, origin, stage, detail, plans=None):
        plans = [] if plans is None else plans
        if (type(version) is not int or origin not in ('manual-check', 'automation')
                or not isinstance(plans, list) or (origin == 'manual-check' and plans)):
            raise PortalError('invalid_portal_report')
        data = {'settingsVersion': version, 'origin': origin, 'stage': stage,
                'detail': detail, 'plans': plans}
        before = utcnow()
        response = self._request('report', data=data)
        after = utcnow()
        expected = {'id': f'{self.hour}:{origin}', 'hour': self.hour, 'origin': origin,
                    'settingsVersion': version, 'stage': stage}
        candidates = [response] + [v for v in response.values() if isinstance(v, dict)]
        for receipt in candidates:
            if (any(receipt.get(k) != v for k, v in expected.items())
                    or type(receipt.get('settingsVersion')) is not int
                    or receipt.get('detail') != detail or not matched_plans(receipt.get('plans'), plans)):
                continue
            updated = timestamp(receipt.get('updatedAt'), 'invalid_portal_receipt_timestamp')
            if not before - timedelta(seconds=60) <= updated <= after + timedelta(seconds=60):
                raise PortalError('stale_portal_receipt')
            return {**expected, 'updatedAt': receipt['updatedAt']}
        raise PortalError('invalid_persisted_portal_receipt')

    def diagnostic(self):
        config = self.config()
        detail = ('Contrôle de liaison sur GitHub Actions '
                  f"{os.environ.get('GITHUB_RUN_ID', '')}/{os.environ.get('GITHUB_RUN_ATTEMPT', '')}. "
                  'Zéro article.')
        receipt = self.report(config['settings']['version'], 'manual-check', 'completed', detail, [])
        return {'receipt': receipt, 'due': config['due'], 'proofCommit': self.proof_commit}
