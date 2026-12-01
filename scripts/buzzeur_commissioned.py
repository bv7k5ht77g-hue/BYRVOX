"""Fact and completeness checks for specifically commissioned features.

This is a separate editorial path for an already-written article, not a fallback
translation engine. Automatic articles still require a separate translation review.
The final publication gate also checks live sources, image license, eight distinct
full translations, deduplication and the owner's current settings.
"""
import re
import importlib.util
import subprocess
import sys

from buzzeur_approval import ApprovalError

KEY = 'tigrino-tilcayo-chaton-felin-bolivie-2026'
from buzzeur_languages import LANGUAGE_CODES as LANGUAGES
MEANING = {
    'fr': ('sauvage', 'protég'),
    'en': ('wild', 'protect'),
    'es': ('silvestre', 'protección'),
    'it': ('selvatic', 'protett'),
    'zh': ('野生', '保护'),
    'ko': ('야생', '보호'),
    'ru': ('дик', 'защищ'),
    'ar': ('بري', 'الحماية'),
}

def review_caine(candidate):
    """Review the specifically commissioned obituary in all eight active locales."""
    if (candidate.get('eventDate') != '2026-12-01'
            or candidate.get('verified') is not True
            or candidate.get('category') != 'cine-series'):
        raise ApprovalError('commissioned_identity_unverified')
    translations = candidate.get('translations')
    if not isinstance(translations, dict) or set(translations) != set(LANGUAGES):
        raise ApprovalError('commissioned_eight_languages_required')
    distinct = set()
    for lang in LANGUAGES:
        item = translations.get(lang)
        if not isinstance(item, dict):
            raise ApprovalError('commissioned_translation_incomplete')
        body = item.get('body')
        if (not all(isinstance(item.get(k), str) and item[k].strip()
                    for k in ('title', 'excerpt', 'alt', 'imageCredit'))
                or not isinstance(body, list) or len(body) != 4
                or not all(isinstance(p, str) and len(p.strip()) > 50 for p in body)):
            raise ApprovalError('commissioned_translation_incomplete')
        prose = ' '.join(body).casefold()
        if not all(anchor in prose for anchor in
                   ('93', '2026', '1964', '1966', '1969', '1987', '2000',
                    '2015', '2023', 'hannah and her sisters',
                    'the cider house rules', 'the great escaper', 'youth')):
            raise ApprovalError('commissioned_translation_facts_unconfirmed')
        if prose in distinct:
            raise ApprovalError('commissioned_duplicate_translation')
        distinct.add(prose)
        if 'Georges Biard' not in item['imageCredit']:
            raise ApprovalError('commissioned_photo_attribution_unverified')
    photo = candidate.get('photo') or {}
    if (photo.get('license') != 'CC BY-SA 3.0'
            or photo.get('credit') != 'Georges Biard'
            or photo.get('sourceUrl') !=
               'https://commons.wikimedia.org/wiki/File:Michael_Caine_Cannes_2015.jpg'):
        raise ApprovalError('commissioned_photo_attribution_unverified')
    return True


NETFLIX_KEY = 'netflix-david-michel-ange-420000-euros-2026'
NETFLIX_IMAGE = (
    'https://commons.wikimedia.org/wiki/'
    'File:Cast_of_David_by_Michelangelo_Buonarroti_in_the_Victoria_and_Albert_Museum.jpg'
)
# The quantities are expressed in thousands in Russian and Arabic, and in
# ten-thousands in Chinese and Korean. Keep the original language units.
NETFLIX_TERMS = {
    'fr': ('recours', 'moulage', 'non l’original'),
    'en': ('appeal', 'cast', 'not the original'),
    'es': ('recurr', 'vaciado', 'no el original'),
    'it': ('ricorso', 'calco', 'non l’originale'),
    'zh': ('上诉', '复制', '并非'),
    'ko': ('불복', '복제품', '아닌'),
    'ru': ('обжал', 'слепок', 'не оригинал'),
    'ar': ('الطعن', 'النسخة', 'ليست'),
}


def review_netflix(candidate):
    """Review the owner's commissioned Netflix/David story, not other drafts."""
    if (candidate.get('eventDate') != '2026-10-08'
            or candidate.get('verified') is not True
            or candidate.get('category') != 'cine-series'):
        raise ApprovalError('commissioned_identity_unverified')
    translations = candidate.get('translations')
    if not isinstance(translations, dict) or set(translations) != set(LANGUAGES):
        raise ApprovalError('commissioned_eight_languages_required')
    distinct = set()
    for lang in LANGUAGES:
        item = translations.get(lang)
        if not isinstance(item, dict):
            raise ApprovalError('commissioned_translation_incomplete')
        body = item.get('body')
        if (not all(isinstance(item.get(k), str) and item[k].strip()
                    for k in ('title', 'excerpt', 'alt', 'imageCredit'))
                or not isinstance(body, list) or len(body) != 4
                or not all(isinstance(p, str) and len(p.strip()) > 50 for p in body)):
            raise ApprovalError('commissioned_translation_incomplete')
        text = ' '.join(body).casefold()
        appeal, replica, not_original = NETFLIX_TERMS[lang]
        if lang in ('zh', 'ko'):
            unit = '万' if lang == 'zh' else '만'
            amounts = [rf'(?<!\d){n}\s*{unit}' for n in (42, 32, 10)]
        elif lang in ('ru', 'ar'):
            unit = 'тысяч' if lang == 'ru' else 'ألف'
            amounts = [rf'(?<!\d){n}\s+{unit}' for n in (420, 320, 100)]
        else:
            amounts = [rf'(?<!\d){n}[ ,.\u00a0\u202f]?000(?!\d)' for n in (420, 320, 100)]
        if (not all(term in text for term in ('2019', '2026', 'netflix services italy',
                                               'eagle pictures', 'panorama films', appeal))
                or not all(re.search(amount, text) for amount in amounts)):
            raise ApprovalError('commissioned_translation_facts_unconfirmed')
        if text in distinct:
            raise ApprovalError('commissioned_duplicate_translation')
        distinct.add(text)
        credit = item['imageCredit'].casefold()
        if (replica not in credit or not_original not in credit
                or 'apk' not in credit or 'cc by 4.0' not in credit):
            raise ApprovalError('commissioned_photo_attribution_unverified')
    photo = candidate.get('photo')
    if (not isinstance(photo, dict)
            or photo.get('sourceUrl') != NETFLIX_IMAGE
            or photo.get('credit') != 'APK'
            or photo.get('license') != 'CC BY 4.0'
            or photo.get('licenseUrl') != 'https://creativecommons.org/licenses/by/4.0/'):
        raise ApprovalError('commissioned_photo_attribution_unverified')
    # The shared approval stage still verifies live sources, downloads and
    # decodes the actual photo, checks duplicates and checks owner settings.
    return True


def review(candidate):
    """Check this commissioned copy without substituting model-generated text."""
    if isinstance(candidate, dict) and candidate.get('eventKey') == NETFLIX_KEY:
        return review_netflix(candidate)
    if isinstance(candidate, dict) and candidate.get('eventKey') == 'michael-caine-alfie-batman-mort-93-ans-2026':
        return review_caine(candidate)
    if (not isinstance(candidate, dict)
            or candidate.get('eventKey') != KEY
            or candidate.get('eventDate') != '2026-09-17'
            or candidate.get('verified') is not True):
        raise ApprovalError('commissioned_identity_unverified')
    translations = candidate.get('translations')
    if not isinstance(translations, dict) or set(translations) != set(LANGUAGES):
        raise ApprovalError('commissioned_eight_languages_required')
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
