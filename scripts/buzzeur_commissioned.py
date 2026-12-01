"""Fact and completeness checks for the specifically commissioned Tigrino feature.

This is a separate editorial path for an already-written article, not a fallback
translation engine. Automatic articles still require independent MT qualification.
The final publication gate also checks live sources, image license, nine distinct
full translations, deduplication and the owner's current settings.
"""
import re
import importlib.util
import subprocess
import sys

from buzzeur_approval import ApprovalError

KEY = 'tigrino-tilcayo-chaton-felin-bolivie-2026'
LANGUAGES = ('fr', 'en', 'es', 'it', 'zh', 'ko', 'ru', 'ar', 'sw')
MEANING = {
    'fr': ('sauvage', 'protég'),
    'en': ('wild', 'protect'),
    'es': ('silvestre', 'protección'),
    'it': ('selvatic', 'protett'),
    'zh': ('野生', '保护'),
    'ko': ('야생', '보호'),
    'ru': ('дик', 'защищ'),
    'ar': ('بري', 'الحماية'),
    'sw': ('mwitu', 'kulind'),
}

def review(candidate):
    """Check this commissioned copy without substituting model-generated text."""
    if (not isinstance(candidate, dict)
            or candidate.get('eventKey') != KEY
            or candidate.get('eventDate') != '2026-09-17'
            or candidate.get('verified') is not True):
        raise ApprovalError('commissioned_identity_unverified')
    translations = candidate.get('translations')
    if not isinstance(translations, dict) or set(translations) != set(LANGUAGES):
        raise ApprovalError('commissioned_nine_languages_required')
    distinct = set()
    for lang in LANGUAGES:
        item = translations.get(lang)
        if not isinstance(item, dict):
            raise ApprovalError('commissioned_translation_incomplete')
        body = item.get('body')
        if (not all(isinstance(item.get(k), str) and item[k].strip()
                    for k in ('title', 'excerpt', 'alt', 'imageCredit'))
                or not isinstance(body, list) or len(body) != 6
                or not all(isinstance(p, str) and len(p.strip()) > 50 for p in body)):
            raise ApprovalError('commissioned_translation_incomplete')
        text = ' '.join(body).casefold()
        if (not all(anchor in text for anchor in ('2017', '2026', '46', 'leopardus tilcayo'))
                or not re.search(r'1[.,]4', text)
                or not all(term in text for term in MEANING[lang])):
            raise ApprovalError('commissioned_translation_facts_unconfirmed')
        if text in distinct:
            raise ApprovalError('commissioned_duplicate_translation')
        distinct.add(text)
    photo = candidate.get('photo') or {}
    if (photo.get('license') != 'CC BY-SA 4.0'
            or photo.get('sourceUrl') !=
               'https://commons.wikimedia.org/wiki/File:Leopardus_tilcayo.jpg'):
        raise ApprovalError('commissioned_photo_attribution_unverified')
    # Old GitHub reruns retain the workflow steps from their original commit.
    # Ensure the image decoder is present rather than waiving image validation.
    if importlib.util.find_spec('PIL') is None:
        try:
            subprocess.run(
                [sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check',
                 '-q', 'pillow==11.3.0'],
                check=True, timeout=120)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            raise ApprovalError('commissioned_photo_decoder_setup_failed') from None
        if importlib.util.find_spec('PIL') is None:
            raise ApprovalError('commissioned_photo_decoder_setup_failed')
    return True
