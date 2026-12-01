"""Cross-check BUZZEUR translations locally with Hy-MT3 and MADLAD-400."""
import argparse
from collections import Counter
import re
import time
import unicodedata

import buzzeur_mt_hy as hy
import buzzeur_mt_madlad as mad


class TranslationError(RuntimeError):
    pass


FIELDS = hy.FIELDS
TOKEN = hy.TOKEN
PROTECTED = hy.PROTECTED
ENGINES = (('Hy-MT3', hy), ('MADLAD', mad))
NUMBER_WORDS = 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()


def words(text):
    return [w.casefold().replace('’', "'") for w in TOKEN.findall(text)]


def name_key(word):
    return word[:-1] if len(word) > 4 and word.endswith('s') and not word.endswith('ss') else word


def compare(source, sw, back):
    # Preserve the existing quantity, explicit entity, polarity and lexical gates.
    hy.validate(source, sw, back)
    original, returned = words(source), words(back)
    if not original or not returned:
        raise TranslationError('sw_no_content')
    # Preserve the first item of an explicitly introduced subject noun phrase in
    # the independent English reading. This catches a substituted actor even if
    # the verb, object and numbers survived. False negatives withhold the item.
    if original[0] in ('a', 'an', 'the', *NUMBER_WORDS) and len(original) > 1:
        anchor = name_key(original[1])
        if anchor not in {name_key(w) for w in returned}:
            raise TranslationError('sw_subject_unconfirmed')
    for token in ('before', 'after', 'without'):
        if (token in original) != (token in returned):
            raise TranslationError('sw_relation_unconfirmed')
    if Counter(w for w in original if w in NUMBER_WORDS) != Counter(w for w in returned if w in NUMBER_WORDS):
        raise TranslationError('sw_written_number_unconfirmed')
    a, b = hy.lexical(source), hy.lexical(back)
    return 2 * len(a & b) / max(1, len(a) + len(b))


def generate(engine, batch, direction, deadline):
    try:
        return engine.generation(batch, direction, deadline)
    except (hy.TranslationError, mad.TranslationError):
        raise TranslationError('sw_engine_unavailable_or_deadline') from None


def checked_segments(sources, deadline, *, fixture=False):
    selected = []
    for start in range(0, len(sources), 4):
        batch = sources[start:start + 4]
        options = [generate(engine, batch, 'en-sw', deadline) for _, engine in ENGINES]
        # Each candidate always gets an independent return from the other model.
        # Identical targets share their reads within this batch.
        distinct = list(dict.fromkeys(sw for group in options for sw in group))
        readings = [dict(zip(distinct, generate(engine, distinct, 'sw-en', deadline), strict=True))
                    for _, engine in ENGINES]
        for pos, source in enumerate(batch):
            choices = []
            diagnostic = []
            for generator_index, (label, _) in enumerate(ENGINES):
                sw = options[generator_index][pos]
                peer = 1 - generator_index
                backs = [readings[n][sw] for n in (peer, generator_index)]
                scores = []
                for back in backs:
                    try:
                        scores.append(compare(source, sw, back))
                    except (hy.TranslationError, TranslationError):
                        scores.append(None)
                if fixture:
                    diagnostic.append((label, sw, *backs, tuple(v is not None for v in scores)))
                if scores[0] is not None:
                    confirmed = [v for v in scores if v is not None]
                    choices.append((len(confirmed), min(confirmed), sum(confirmed), sw))
            if fixture:
                print('Synthetic candidates:', repr(source), repr(diagnostic), flush=True)
            if not choices:
                raise TranslationError('sw_no_independently_verified_translation')
            selected.append(max(choices, key=lambda c: c[:3])[-1])
    return selected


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
        translated = checked_segments(units, deadline)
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


FIXTURES = (
    ('The library displayed 17 maps.', (r'maktaba', r'\bramani\b', r'onyesh|onesh', r'\b17\b')),
    ('Amina visited Nairobi in 2024.', (r'\bamina\b', r'\bnairobi\b', r'\b2024\b', r'tembele')),
    ('The museum did not sell the photographs.', (r'makumbusho', r'\bpicha\b', r'\b(?:ha|si)\w*', r'uza')),
    ('The singer postponed the concert because the venue flooded.',
     (r'mwimbaji|mwanamuziki', r'ahirish|sogez', r'tamasha|konser', r'sababu|kwani|kutokana', r'furik|jaa maji')),
    ('The exhibition opens on 12 March in Nairobi and admission is free.',
     (r'maonyesh|maonesh', r'fungul|funguk|anz', r'\b12\b', r'machi', r'nairobi', r'bure|bila malipo')),
    ('Two volunteers photographed a turtle before returning it to the sea.',
     (r'wawili|\b2\b', r'jitole', r'picha', r'kasa', r'kabla', r'rudish|rejesh', r'bahari')),
)


def self_test():
    deadline = time.monotonic() + 260
    failures = []
    for source, anchors in FIXTURES:
        try:
            sw = checked_segments([source], deadline, fixture=True)[0]
            normalized = unicodedata.normalize('NFKC', sw).casefold()
            if not all(re.search(term, normalized) for term in anchors):
                raise TranslationError('sw_synthetic_meaning_or_entity_lost')
            print('Verified synthetic sentence:', repr(source), repr(sw), flush=True)
        except TranslationError as exc:
            failures.append(str(exc))
            print('Withheld synthetic sentence:', repr(source), str(exc), flush=True)
    # These incorrect targets are only negative tests. They never enter the
    # translator or its scoring rules as examples, prompts or substitutions.
    wrong = [(0, 'Kitabu hiki kina sura 17.'), (2, 'Muuzi hakuuza picha.')]
    for number, sw in wrong:
        source = FIXTURES[number][0]
        for name, engine in ENGINES:
            back = generate(engine, [sw], 'sw-en', deadline)[0]
            try:
                compare(source, sw, back)
            except (hy.TranslationError, TranslationError):
                continue
            failures.append('sw_bad_candidate_accepted')
            print('Negative test unexpectedly passed:', name, repr(source), repr(sw), repr(back), flush=True)
    if failures:
        raise TranslationError('sw_qualification_failed: ' + ', '.join(failures))
    print('Six independent-translation fixtures passed; both substitutions rejected by both readers.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('prepare', 'self-test'))
    mode = parser.parse_args().mode
    if mode == 'prepare':
        deadline = time.monotonic() + 540
        for _, engine in ENGINES:
            engine.prepare(deadline)
        print('Pinned local translation models verified.')
    else:
        self_test()
