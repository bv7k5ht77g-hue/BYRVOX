"""Offline BUZZEUR English–Swahili translation and back-translation checks.

Weights: Google MADLAD-400-3B-MT, Apache License 2.0, CTranslate2 int8
conversion by Zoowr, https://huggingface.co/Zoowr/madlad400-3b-mt-ct2-int8.
We use the unmodified converted weights and include the original license.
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


REVISION = 'dc87a252892a42d835675f68543d574709d1d8f1'
REPOSITORY = 'Zoowr/madlad400-3b-mt-ct2-int8'
FILES = {
    'config.json': (234, '5b74d87fd940afd7074813842dd5ca399fe288381e5a35d73fdef957cb6083b9'),
    'model.bin': (2_950_208_324, '2725586867e4ed59b2d16ecdfb58ed80086c9d60084572e64afd8765d62cac3f'),
    'shared_vocabulary.json': (5_733_100, '96a87e56790161e612568fd3a9917c3eb05100632dbda0eb0f202dfc1890d91d'),
    'spiece.model': (4_427_844, 'ef11ac9a22c7503492f56d48dce53be20e339b63605983e9f27d2cd0e0f3922c'),
    'LICENSE': (11_358, 'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30'),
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
    return root / 'madlad400-3b' / REVISION


def checksum(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def prepare(deadline):
    dest = model_dir()
    dest.mkdir(parents=True, exist_ok=True)
    for name, (bound, expected) in FILES.items():
        check_time(deadline)
        path = dest / name
        if path.is_file() and path.stat().st_size == bound and checksum(path) == expected:
            continue
        url = f'https://huggingface.co/{REPOSITORY}/resolve/{REVISION}/{name}'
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
    try:
        import ctranslate2
        import sentencepiece
        path = model_dir()
        for name, (size, digest) in FILES.items():
            local = path / name
            if local.stat().st_size != size or checksum(local) != digest:
                raise TranslationError('sw_model_integrity')
        tokenizer = sentencepiece.SentencePieceProcessor(model_file=str(path / 'spiece.model'))
        translator = ctranslate2.Translator(str(path), device='cpu', compute_type='int8',
                                            inter_threads=1, intra_threads=min(4, os.cpu_count() or 1))
        return tokenizer, translator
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


def generation(texts, direction, deadline, alternatives=1):
    check_time(deadline)
    tokenizer, translator = model()
    tag = {'en-sw': '<2sw>', 'fr-sw': '<2sw>', 'sw-en': '<2en>', 'en-fr': '<2fr>', 'fr-en': '<2en>'}[direction]
    results = []
    for index in range(0, len(texts), 4):
        check_time(deadline)
        batch = texts[index:index + 4]
        tokens = [tokenizer.encode(tag + ' ' + text, out_type=str) + ['</s>'] for text in batch]
        width = max(map(len, tokens))
        if width > 375:
            raise TranslationError('sw_segment_too_long')
        cap = min(460, max(30, math.ceil(2.5 * width) + 12))
        jobs = translator.translate_batch(tokens, beam_size=max(5, alternatives), num_hypotheses=alternatives,
                                          max_decoding_length=cap, max_input_length=0, asynchronous=True)
        for job in jobs:
            while not job.done():
                check_time(deadline)
                time.sleep(.15)
            check_time(deadline)
            options = [tokenizer.decode([p for p in words if p not in ('<pad>', '</s>')])
                       for words in job.result().hypotheses if len(words) < cap and '<unk>' not in words]
            if not options:
                raise TranslationError('sw_generation_incomplete')
            results.append(options if alternatives > 1 else options[0])
    return results


def semantic_overlap(source, back):
    expected, actual = lexical(source), lexical(back)
    if not expected and not actual:
        return 1.0
    return 2 * len(expected & actual) / max(1, len(expected) + len(actual))


def select_translation(units, deadline, *, diagnostic=False):
    """Rank local hypotheses by the retained English meaning, including a French pivot if needed."""
    result = []
    for start in range(0, len(units), 4):
        source_batch = units[start:start + 4]
        choices = [[] for _ in source_batch]
        direct = generation(source_batch, 'en-sw', deadline, alternatives=5)

        def compare(options, positions):
            candidates = [(position, target) for position, group in zip(positions, options, strict=True)
                          for target in dict.fromkeys(group) if target.strip()]
            backs = generation([sw for _, sw in candidates], 'sw-en', deadline)
            for (position, sw), back in zip(candidates, backs, strict=True):
                source = source_batch[position]
                try:
                    validate(source, sw, back)
                except TranslationError:
                    continue
                score = semantic_overlap(source, back)
                choices[position].append((score, sw, back))

        compare(direct, range(len(source_batch)))
        needs_pivot = [pos for pos, valid in enumerate(choices) if not valid or max(c[0] for c in valid) < .78]
        if needs_pivot:
            sources = [source_batch[pos] for pos in needs_pivot]
            french = generation(sources, 'en-fr', deadline)
            english_check = generation(french, 'fr-en', deadline)
            retained, positions = [], []
            for pos, source, intermediate, returned in zip(needs_pivot, sources, french, english_check, strict=True):
                try:
                    validate(source, intermediate, returned)
                except TranslationError:
                    continue
                retained.append(intermediate)
                positions.append(pos)
            if retained:
                compare(generation(retained, 'fr-sw', deadline, alternatives=5), positions)
        for pos, valid in enumerate(choices):
            if not valid:
                if diagnostic:
                    print('Rejected synthetic translations:', repr(source_batch[pos]), repr(direct[pos]), flush=True)
                raise TranslationError('sw_no_faithful_hypothesis')
            score, target, back = max(valid, key=lambda entry: entry[0])
            if diagnostic:
                print('Synthetic check:', repr(source_batch[pos]), repr(target), repr(back), flush=True)
            result.append(target)
    return result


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
        translated = select_translation(units, deadline)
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
    sw = select_translation(inputs, deadline, diagnostic=True)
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
        print('Pinned MADLAD-400 local translation model is ready.')
    else:
        self_test()
