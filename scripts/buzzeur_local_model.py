"""BUZZEUR's one-shot, offline CPU inference benchmark. No portal or editorial traffic."""
import argparse
import base64
import concurrent.futures
from contextlib import contextmanager
import hashlib
import http.client
import json
import mimetypes
import os
from pathlib import Path
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
import zlib

REVISION = '1cd86afb9a95c410a6038ab3b40d8b578c892266'
WEIGHTS = 'https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/' + REVISION + '/'
RUNTIME = 'https://github.com/ggml-org/llama.cpp/releases/download/b12887/llama-b12887-bin-ubuntu-x64.tar.gz'
FILES = {
    'llama.tar.gz': (RUNTIME, 23611552, 'f4c45856f2afe0505333cd04893526c506ba76b90a98a32ce56319cfb517b620'),
    'Qwen3VL-4B-Instruct-Q4_K_M.gguf': (WEIGHTS + 'Qwen3VL-4B-Instruct-Q4_K_M.gguf', 2497281664,
                                          '66358cb18bb6b3b1b6675aa412c7a88ef01d228f481184d13668e5201c730a0a'),
    'mmproj-Qwen3VL-4B-Instruct-F16.gguf': (WEIGHTS + 'mmproj-Qwen3VL-4B-Instruct-F16.gguf', 836180256,
                                            '256f3a43bd4205ffef48d6b92715e1e70b5b0e9aef06522584967513a9985331'),
}


class LocalModelError(RuntimeError):
    pass


def check(path, size, digest):
    if not path.is_file() or path.is_symlink() or path.stat().st_size != size:
        return False
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest() == digest


def install(cache):
    """Cache only the three upstream public assets. Verify them even on cache hits."""
    cache.mkdir(parents=True, exist_ok=True)
    def asset(item):
        name, (url, size, digest) = item
        dest = cache / name
        if check(dest, size, digest):
            return
        handle, partial = tempfile.mkstemp(dir=cache, prefix='.partial-')
        os.close(handle)
        partial = Path(partial)
        try:
            process = subprocess.run(['curl', '--disable', '--silent', '--fail', '--location',
                                      '--proto', '=https', '--proto-redir', '=https',
                                      '--connect-timeout', '20', '--max-time', '420',
                                      '--output', str(partial), '--write-out', '%{response_code}', url],
                                     capture_output=True, text=True, timeout=432)
            if process.returncode:
                code = process.stdout.strip()
                raise LocalModelError('public_asset_http_' + (code if code.isdecimal() else 'failed') + '_' + name)
            if not check(partial, size, digest):
                raise LocalModelError('public_asset_integrity_failure_' + name)
            partial.replace(dest)
        finally:
            partial.unlink(missing_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(asset, FILES.items()))


class LocalModel:
    def __init__(self, port, key, proc):
        self.port, self.key, self.process = port, key, proc
        self.metrics = {}

    def request(self, method, path, payload=None, timeout=10):
        client = http.client.HTTPConnection('127.0.0.1', self.port, timeout=timeout)
        body = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
        try:
            client.request(method, path, body=body, headers={'Content-Type':'application/json',
                           'Authorization':'Bearer ' + self.key})
            response = client.getresponse()
            if response.status != 200:
                raise LocalModelError('local_llama_http_' + str(response.status))
            return json.loads(response.read(2_000_000))
        finally:
            client.close()

    def ask(self, prompt, *, image_paths=(), image_bytes=(), max_tokens=2000, timeout=290):
        content = [{'type':'text', 'text':prompt}]
        images = list(image_bytes)
        for path in image_paths:
            path = Path(path)
            mime = mimetypes.guess_type(path.name)[0]
            images.append((mime, path.read_bytes()))
        for mime, raw in images:
            if mime not in ('image/png','image/jpeg','image/webp') or len(raw) > 8 * 1024 * 1024:
                raise LocalModelError('unsupported_image')
            data = 'data:' + mime + ';base64,' + base64.b64encode(raw).decode()
            content.append({'type':'image_url', 'image_url':{'url':data}})
        started = time.monotonic()
        try:
            answer = self.request('POST', '/v1/chat/completions', {'model':'BUZZEUR-local', 'messages':[
                {'role':'user','content':content}], 'max_tokens':max_tokens, 'temperature':0,
                'response_format':{'type':'json_object'}, 'stream':False}, timeout=timeout)
            choice = answer['choices'][0]
            if choice['finish_reason'] != 'stop':
                raise LocalModelError('local_output_incomplete')
            decoded = json.loads(choice['message']['content'])
            if not isinstance(decoded, dict):
                raise ValueError()
        except (KeyError, IndexError, TypeError, ValueError, OSError, http.client.HTTPException):
            raise LocalModelError('local_inference_failed_or_timed_out') from None
        elapsed = round(time.monotonic() - started, 2)
        self.metrics = {'elapsedSeconds':elapsed,'outputTokens':answer.get('usage', {}).get('completion_tokens', 0),
                        'generationTokensPerSecond':round(answer.get('timings', {}).get('predicted_per_second', 0), 2)}
        return decoded


@contextmanager
def local_model(cache):
    cache = Path(cache)
    install(cache)
    with tempfile.TemporaryDirectory(prefix='buzzeur-llama-') as tmp:
        with tarfile.open(cache / 'llama.tar.gz') as archive:
            archive.extractall(tmp, filter='data')
        found = list(Path(tmp).rglob('llama-server'))
        if len(found) != 1:
            raise LocalModelError('llama_server_not_found')
        server = found[0]
        model = cache / 'Qwen3VL-4B-Instruct-Q4_K_M.gguf'
        projector = cache / 'mmproj-Qwen3VL-4B-Instruct-F16.gguf'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        key = secrets.token_urlsafe(32)
        proc = subprocess.Popen([str(server), '--model', str(model), '--mmproj', str(projector),
                '--host', '127.0.0.1', '--port', str(port), '--alias','BUZZEUR-local','--offline',
                '--parallel','1','--threads','4','--ctx-size','12288','--n-gpu-layers','0','--no-webui',
                '--image-max-tokens','512','--log-disable','--no-warmup'],
                env={'PATH':os.environ['PATH'],'HOME':tmp,'LD_LIBRARY_PATH':str(server.parent),'LLAMA_API_KEY':key},
                cwd=tmp, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        llm = LocalModel(port, key, proc)
        try:
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise LocalModelError('llama_start_failed_' + str(proc.returncode))
                try:
                    if llm.request('GET','/health').get('status') == 'ok':
                        break
                except (OSError,LocalModelError,ValueError,http.client.HTTPException):
                    pass
                time.sleep(1)
            else:
                raise LocalModelError('llama_start_timeout')
            yield llm
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def png(colors):
    def chunk(name, data):
        return struct.pack('!I',len(data))+name+data+struct.pack('!I',zlib.crc32(name+data))
    row = b'\0' + bytes(colors[0]) * 112 + bytes(colors[1]) * 112
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('!2I5B',224,112,8,2,0,0,0))
            + chunk(b'IDAT', zlib.compress(row * 112)) + chunk(b'IEND', b''))


def probe(cache):
    palette = {'red':(240,10,10),'green':(10,190,20),'blue':(15,20,245),'yellow':(250,240,10)}
    names = secrets.SystemRandom().sample(list(palette), 2)
    with local_model(cache) as llm:
        reply = llm.ask('Read the two coloured rectangles. JSON only: {"left":"color in English",'
                        '"right":"color in English"}. Select red, green, blue or yellow for each.',
                        image_bytes=[('image/png',png([palette[k] for k in names]))], max_tokens=70)
        if [str(reply.get(k,'')).strip().lower() for k in ('left','right')] != names:
            raise LocalModelError('visual_prequalification_failed')
        visual_metrics = llm.metrics.copy()
        expected = {'fr','en','es','it','zh','ko','ru','ar','sw'}
        reply = llm.ask('Translate the synthetic test sentence "A library displayed 17 maps." into French, English, '
                        'Spanish, Italian, Simplified Chinese, Korean, Russian, Arabic and Swahili. Use the ASCII '
                        'numeral 17 in every translation. Return a JSON object with keys fr,en,es,it,zh,ko,ru,ar,sw, '
                        'each containing a single translated string.', max_tokens=530)
        if (set(reply) != expected or any(not isinstance(v,str) or '17' not in v for v in reply.values())
                or len(set(reply.values())) != len(expected)):
            raise LocalModelError('multilingual_fixture_failed')
        return {'mode':'synthetic_local_model_probe', 'weightsVerified':True, 'randomImageMatched':True,
                'languageKeys':sorted(expected), 'fixtureTranslations':reply,'imageMetrics':visual_metrics,
                'textMetrics':llm.metrics,'editorialArticles':0}


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--cache', required=True, type=Path)
    args.add_argument('--probe', required=True, action='store_true')
    opts = args.parse_args()
    try:
        print(json.dumps(probe(opts.cache), ensure_ascii=False))
    except LocalModelError as error:
        sys.exit(str(error))
