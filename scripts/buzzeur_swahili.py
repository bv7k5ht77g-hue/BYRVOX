"""Offline BUZZEUR English–Swahili translation and back-translation checks.

Weights: Tencent, Hy-MT3-1.8B, Apache 2.0, official Q8_0 GGUF,
https://huggingface.co/tencent/Hy-MT3-1.8B-GGUF. The locally hosted, dated
upstream translation model is used under its Apache license.
Only 'prepare' downloads files. No article or private setting is sent anywhere.
"""
import argparse
import atexit
import http.client
import json
import secrets
import socket
import subprocess
import tarfile
from collections import Counter
from functools import lru_cache
import hashlib
import math
import os
from pathlib import Path
import re
import tempfile
import time
import urllib.request


class TranslationError(RuntimeError):
    pass


REVISION = '02969629feae5b30a9c084179517a5de188f8862'
MODEL_NAME = 'Hy-MT3-1.8B-Q8_0.gguf'
MODEL_BASE = 'https://huggingface.co/tencent/Hy-MT3-1.8B-GGUF/resolve/' + REVISION + '/'
RUNTIME = 'https://github.com/ggml-org/llama.cpp/releases/download/b12887/llama-b12887-bin-ubuntu-x64.tar.gz'
FILES = {
    MODEL_NAME: (MODEL_BASE + MODEL_NAME, 1_908_528_448, '03e246991a57d31fe01ac203331e032eabd327ffd0098e570411b811f6119af8'),
    'llama.tar.gz': (RUNTIME, 23_611_552, 'f4c45856f2afe0505333cd04893526c506ba76b90a98a32ce56319cfb517b620'),
}
FIELDS = ('title', 'excerpt', 'body', 'alt', 'imageCredit')
PROTECTED = re.compile(r'(https?://[^\s<>]+|©\s*[0-9]{4}|(?<!\w)CC(?:0| BY(?:-SA)?)(?: [0-9]\.[0-9])?(?!\w))')
TOKEN = re.compile(r"[^\W\d_]+(?:[-’'][^\W\d_]+)*", re.UNICODE)
NUMBERS = re.compile(r'\d+(?:[.,:/-]\d+)*')
NEGATIVE = re.compile(r"\b(no|not|never|neither|without|cannot|can't|didn't|isn't|wasn't|won't|hasn't|haven't|weren't)\b", re.I)
STOP = set('a an the to this that of in with into on at for by and from was were is are be been had has have as it its they their he she his her or but s'.split())
# Common relative-time words and month names may change in a valid back translation.
TIME_WORDS = set('Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July August September October November December'.split())


def check_time(deadline):
    if time.monotonic() >= deadline:
        raise TranslationError('sw_translation_deadline')


def model_dir():
    root = Path(os.environ.get('BUZZEUR_MT_DIR', Path.home() / '.cache' / 'buzzeur-mt'))
    return root / 'hy-mt3-1.8b' / REVISION


def checksum(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def prepare(deadline):
    dest = model_dir()
    dest.mkdir(parents=True, exist_ok=True)
    for name, (url, bound, expected) in FILES.items():
        check_time(deadline)
        path = dest / name
        if path.is_file() and path.stat().st_size == bound and checksum(path) == expected:
            continue
        with tempfile.NamedTemporaryFile(dir=dest, delete=False) as out:
            temp = Path(out.name)
        try:
            digest = hashlib.sha256()
            total = 0
            with urllib.request.urlopen(url, timeout=45) as response, temp.open('wb') as out:
                while True:
                    check_time(deadline)
                    chunk = response.read(4 * 1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > bound:
                        raise TranslationError('sw_model_download_size')
                    digest.update(chunk)
                    out.write(chunk)
            if total != bound or digest.hexdigest() != expected:
                raise TranslationError('sw_model_download_integrity')
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


@lru_cache(maxsize=1)
def model():
    cache = model_dir()
    for name, (_, size, digest) in FILES.items():
        file = cache / name
        if not file.is_file() or file.stat().st_size != size or checksum(file) != digest:
            raise TranslationError('sw_local_model_integrity')
    temp = tempfile.TemporaryDirectory(prefix='buzzeur-translation-')
    proc = None
    try:
        with tarfile.open(cache / 'llama.tar.gz') as archive:
            archive.extractall(temp.name, filter='data')
        servers = list(Path(temp.name).rglob('llama-server'))
        if len(servers) != 1:
            raise TranslationError('sw_local_server_missing')
        server = servers[0]
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        key = secrets.token_urlsafe(32)
        proc = subprocess.Popen([str(server), '--model', str(cache / MODEL_NAME), '--host', '127.0.0.1',
                                 '--port', str(port), '--alias', 'BUZZEUR-MT', '--offline', '--parallel', '1',
                                 '--threads', '4', '--ctx-size', '4096', '--n-gpu-layers', '0', '--no-webui',
                                 '--no-warmup', '--jinja', '--log-disable'],
                                env={'PATH': os.environ['PATH'], 'HOME': temp.name, 'LD_LIBRARY_PATH': str(server.parent),
                                     'LLAMA_API_KEY': key},
                                cwd=temp.name, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise TranslationError('sw_local_server_start_failed')
            try:
                if server_request(port, key, '/health', None, 2).get('status') == 'ok':
                    break
            except (OSError, http.client.HTTPException, TranslationError):
                pass
            time.sleep(.3)
        else:
            raise TranslationError('sw_local_server_timeout')
    except Exception:
        if proc and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        temp.cleanup()
        raise
    def close():
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        temp.cleanup()
    atexit.register(close)
    return port, key


def server_request(port, key, path, payload, timeout):
    client = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
    try:
        raw = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
        client.request('POST' if raw else 'GET', path, raw, headers={'Content-Type':'application/json',
                       'Authorization':'Bearer ' + key})
        response = client.getresponse()
        if response.status != 200:
            raise TranslationError('sw_local_inference_http_' + str(response.status))
        return json.loads(response.read(2_000_000))
    finally:
        client.close()


@lru_cache(maxsize=1500)
def lexical(text):
    words = [w.casefold().replace('’', "'") for w in TOKEN.findall(text)]
    words = [w for w in words if w not in STOP]
    return {re.sub(r'(?:ing|ed|s)$', '', w) if len(w) > 5 else w for w in words}


def entity_check(source, target, back):
    # Resolve names in either direction. This tolerates standard localized names
    # when the reverse model restores the original spelling.
    targets = ' ' + title_format(target + ' ' + back) + ' '
    for match in TOKEN.finditer(source):
        word = match.group()
        acronym = len(word) >= 2 and word.isupper()
        medial_name = match.start() > 0 and word[0].isupper() and not source[:match.start()].rstrip().endswith(('.', '!', '?', ':'))
        if ((acronym or medial_name) and word not in TIME_WORDS
                and not re.search(r'\b' + re.escape(title_format(word)) + r'\b', targets)):
            raise TranslationError('sw_entity_mismatch')


def title_format(text):
    return text.casefold().replace('’', "'")


def validate(source, sw, back):
    if not sw.strip() or not back.strip():
        raise TranslationError('sw_empty_translation')
    source_numbers = Counter(NUMBERS.findall(source))
    if source_numbers != Counter(NUMBERS.findall(sw)) or source_numbers != Counter(NUMBERS.findall(back)):
        raise TranslationError('sw_quantity_mismatch')
    entity_check(source, sw, back)
    if bool(NEGATIVE.search(source)) != bool(NEGATIVE.search(back)):
        raise TranslationError('sw_polarity_mismatch')
    expected, actual = lexical(source), lexical(back)
    if expected and (not actual or len(expected & actual) / min(len(expected), len(actual)) < .48
                     or len(expected & actual) / len(expected) < .32):
        raise TranslationError('sw_back_translation_mismatch')
    if len(TOKEN.findall(source)) >= 4 and title_format(source) == title_format(sw):
        raise TranslationError('sw_untranslated_segment')


def generation(texts, direction, deadline):
    check_time(deadline)
    port, key = model()
    language = {'en-sw': 'Swahili (Kiswahili)', 'sw-en': 'English'}[direction]
    results = []
    for text in texts:
        check_time(deadline)
        prompt = (f'Translate the following text into {language}. Output only the translation. '
                  'Preserve the facts, the meaning of the verbs, all proper names, numerals and negations.\n\n' + text)
        payload = {'model': 'BUZZEUR-MT', 'messages': [{'role': 'user', 'content': prompt}],
                   'seed': 413, 'temperature': 0.2, 'top_p': 0.6, 'top_k': 20, 'repeat_penalty': 1.05,
                   'max_tokens': min(1024, max(72, len(text) + 32)), 'stream': False}
        try:
            response = server_request(port, key, '/v1/chat/completions', payload,
                                      max(.1, min(100, deadline - time.monotonic())))
            choice = response['choices'][0]
            answer = choice['message']['content'].strip()
            if choice['finish_reason'] != 'stop' or not answer or len(answer) > 4 * len(text) + 160:
                raise TranslationError('sw_generation_incomplete')
        except (OSError, ValueError, KeyError, IndexError, http.client.HTTPException):
            raise TranslationError('sw_generation_failed') from None
        results.append(answer)
    return results


def translate_fields(fields, deadline):
    units, layouts = [], []
    for field in fields:
        if not isinstance(field, str) or not field.strip() or len(field) > 6000:
            raise TranslationError('sw_input_invalid')
        layout = []
        # Leave rights strings and source URLs verbatim, without sending them
        # anywhere. Preserve sentence order independently within each field.
        for chunk in PROTECTED.split(field.strip()):
            if not chunk:
                continue
            if PROTECTED.fullmatch(chunk) or not TOKEN.search(chunk):
                layout.append(chunk)
                continue
            if chunk[0].isspace():
                layout.append(' ')
            for sentence in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9“"])', chunk.strip()):
                if layout and isinstance(layout[-1], int):
                    layout.append(' ')
                layout.append(len(units))
                units.append(sentence)
            if chunk[-1].isspace():
                layout.append(' ')
        layouts.append(layout)
    if units:
        translated = generation(units, 'en-sw', deadline)
        back_translated = generation(translated, 'sw-en', deadline)
        for src, target, back in zip(units, translated, back_translated, strict=True):
            validate(src, target, back)
    else:
        translated = []
    return [''.join(translated[p].strip() if isinstance(p, int) else p for p in layout).strip()
            for layout in layouts]


def translate_article(english, *, deadline):
    if not isinstance(english, dict) or not all(k in english for k in FIELDS):
        raise TranslationError('sw_article_fields_invalid')
    body = english['body']
    if not isinstance(body, list) or not 4 <= len(body) <= 40:
        raise TranslationError('sw_article_paragraphs_invalid')
    strings = [english['title'], english['excerpt'], *body, english['alt'], english['imageCredit']]
    values = translate_fields(strings, deadline)
    return dict(title=values[0], excerpt=values[1], body=values[2:-2], alt=values[-2], imageCredit=values[-1])


def self_test():
    inputs = ['The library displayed 17 maps.', 'Amina visited Nairobi in 2024.',
              'The museum did not sell the photographs.']
    deadline = time.monotonic() + 210
    sw = generation(inputs, 'en-sw', deadline)
    back = generation(sw, 'sw-en', deadline)
    for src, target, en in zip(inputs, sw, back, strict=True):
        print('Synthetic check:', repr(src), repr(target), repr(en), flush=True)
    for src, target, en in zip(inputs, sw, back, strict=True):
        validate(src, target, en)
    # These lexical families are part of the synthetic diagnostic only. An
    # unchanged number, generic back-translation, or transliteration cannot pass it.
    if not all(re.search(term, sw[0], re.I) for term in ('maktaba', r'\bramani\b', 'onyesh|onesh')):
        raise TranslationError('sw_synthetic_maps_meaning')
    if any(w not in sw[1].casefold() for w in ('amina', 'nairobi', '2024')):
        raise TranslationError('sw_synthetic_named_entities')
    if not re.search(r'\bpicha\b', sw[2], re.I) or not re.search(r'\b(?:ha|si)\w*', sw[2], re.I):
        raise TranslationError('sw_synthetic_negation')
    print('Swahili semantic checks passed for maps, display, quantity, names and negation.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('prepare', 'self-test'))
    args = parser.parse_args()
    if args.mode == 'prepare':
        prepare(time.monotonic() + 420)
        print('Pinned Hy-MT3 local translation model is ready.')
    else:
        self_test()
