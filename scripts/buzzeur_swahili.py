"""Offline BUZZEUR English–Swahili translation and back-translation checks.

Weights: HPLT (High Performance Language Technologies), HPLT MT v1.0 OPUS,
https://huggingface.co/HPLT/translate-en-sw-v1.0-hplt_opus and
https://huggingface.co/HPLT/translate-sw-en-v1.0-hplt_opus, CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/). We use the unmodified weights.
Only 'prepare' downloads files. No article or private setting is sent anywhere.
"""
import argparse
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


MODELS = {
    'en-sw': ('2cdd1693a45d123c73b07677f94abb4d6c662b4a', 'model.safetensors',
              '61c7e10271cfd5ff285d2113d8f4751df11ad84edc5ff76411052bdf5de2ff2b'),
    'sw-en': ('f8567553f81176b1a1af2c68c1ee7f119e5687f4', 'pytorch_model.bin',
              'ebf86ff92f984d5a1dc3f8fd23c28b7649b8a99324aa641997d84bab29195176'),
}
FILES = ('README.md', 'config.json', 'generation_config.json', 'source.spm', 'target.spm',
         'special_tokens_map.json', 'tokenizer_config.json', 'vocab.json')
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


def model_dir(direction):
    root = Path(os.environ.get('BUZZEUR_MT_DIR', Path.home() / '.cache' / 'buzzeur-mt'))
    return root / direction / MODELS[direction][0]


def checksum(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def prepare(deadline):
    # Immutable revisions and an explicit allowlist keep each model below 245 MB.
    for direction, (revision, weights, expected) in MODELS.items():
        dest = model_dir(direction)
        dest.mkdir(parents=True, exist_ok=True)
        for name in (*FILES, weights):
            check_time(deadline)
            path = dest / name
            bound = 230_000_000 if name == weights else (2_000_000 if name in ('vocab.json', 'source.spm', 'target.spm') else 100_000)
            if path.is_file() and 0 < path.stat().st_size <= bound:
                if name != weights or checksum(path) == expected:
                    continue
            url = f'https://huggingface.co/HPLT/translate-{direction}-v1.0-hplt_opus/resolve/{revision}/{name}'
            with tempfile.NamedTemporaryFile(dir=dest, delete=False) as out:
                temp = Path(out.name)
            try:
                with urllib.request.urlopen(url, timeout=30) as response, temp.open('wb') as out:
                    total = 0
                    while True:
                        check_time(deadline)
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > bound:
                            raise TranslationError('sw_model_download_size')
                        out.write(chunk)
                if not total or (name == weights and checksum(temp) != expected):
                    raise TranslationError('sw_model_download_integrity')
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)


@lru_cache(maxsize=2)
def model(direction):
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    os.environ['TORCH_FORCE_WEIGHTS_ONLY_LOAD'] = '1'
    try:
        import torch
        from transformers import MarianMTModel, MarianTokenizer
        path = model_dir(direction)
        _, weight, digest = MODELS[direction]
        if not path.is_dir() or checksum(path / weight) != digest:
            raise TranslationError('sw_model_integrity')
        torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
        tokenizer = MarianTokenizer.from_pretrained(path, local_files_only=True)
        # Each directory holds precisely one pinned weight format. PyTorch's
        # restricted loader is forced for the upstream reverse-model checkpoint.
        translator = MarianMTModel.from_pretrained(path, local_files_only=True).float().eval()
        return torch, tokenizer, translator
    except (ImportError, OSError, ValueError, RuntimeError):
        raise TranslationError('sw_local_model_unavailable') from None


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
    torch, tokenizer, translator = model(direction)
    results = []
    for index in range(0, len(texts), 4):
        check_time(deadline)
        batch = texts[index:index + 4]
        tokens = tokenizer(batch, return_tensors='pt', padding=True, truncation=False)
        width = int(tokens['input_ids'].shape[1])
        if width > 375:
            raise TranslationError('sw_segment_too_long')
        max_new = min(460, max(30, math.ceil(2.5 * width) + 12))
        with torch.inference_mode():
            ids = translator.generate(**tokens, do_sample=False, num_beams=4, max_new_tokens=max_new,
                                      max_time=max(1., deadline - time.monotonic()), early_stopping=True)
        check_time(deadline)
        for row in ids:
            # A forced terminal token at the configured limit can conceal truncation.
            if len(row) >= max_new + 1 and int(row[-2]) not in (tokenizer.eos_token_id, tokenizer.pad_token_id):
                raise TranslationError('sw_generation_truncated')
        results.extend(tokenizer.batch_decode(ids, skip_special_tokens=True))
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
        print('Pinned HPLT English–Swahili models are ready.')
    else:
        self_test()
