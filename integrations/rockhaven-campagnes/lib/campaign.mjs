import calendar from './season-logic.cjs';
import products from './catalog.cjs';

const fallbackLanguages = {
  CA: 'fr', US: 'en', FR: 'fr', HT: 'fr', GB: 'en', DO: 'es',
  BE: 'fr', CH: 'fr', ES: 'es', GP: 'fr', MQ: 'fr', MX: 'es', CL: 'es',
};
const copy = {
  fr: { disclosure: 'PUBLICITÉ', product: 'Découvrir le produit', taktiboom: 'Découvrir TAKTIBOOM' },
  en: { disclosure: 'ADVERTISEMENT', product: 'Explore the product', taktiboom: 'Explore TAKTIBOOM' },
  es: { disclosure: 'PUBLICIDAD', product: 'Conocer el producto', taktiboom: 'Conocer TAKTIBOOM' },
};
const translatedThemes = {
  en: {
    classic: 'Signature', christmas: 'Christmas', 'new-year': 'New Year', valentine: 'Valentine’s Day',
    easter: 'Easter', spring: 'Spring', summer: 'Summer', fall: 'Fall', winter: 'Winter',
  },
  es: {
    classic: 'Selección', christmas: 'Navidad', 'new-year': 'Año Nuevo', valentine: 'San Valentín',
    easter: 'Pascua', spring: 'Primavera', summer: 'Verano', fall: 'Otoño', winter: 'Invierno',
  },
};
const wide = Object.freeze({ width: 1200, height: 400 });
const square = Object.freeze({ width: 1080, height: 1080 });
const timeZone = 'America/Toronto';

function parseLanguageList(raw) {
  return (raw ?? '').slice(0, 512).split(',').map((entry) => {
    const [rawTag, preference] = entry.trim().split(';');
    const tag = rawTag.trim();
    const quality = preference ? Number(preference.match(/^\s*q=([0-9.]+)\s*$/i)?.[1]) : 1;
    return { tag, quality };
  }).filter(({ tag, quality }) =>
    /^[a-z]{2,3}(?:-[a-z\d]{2,8})*$/i.test(tag) && quality > 0 && quality <= 1,
  ).sort((a, b) => b.quality - a.quality).map(({ tag }) => tag);
}

function validMarket(market) {
  const key = market?.trim().toUpperCase();
  return key && calendar.currencyForMarket(key) ? key : null;
}

export function fixedProduct(id) {
  return Object.hasOwn(products, id) ? products[id] : null;
}

export function buildCampaign(url, headers, now = new Date(), catalogueProduct = null) {
  const query = url.searchParams;
  const id = query.get('product') ?? 'altiere-ph9-750';
  const product = fixedProduct(id) ?? catalogueProduct;
  if (!product) return { error: 'Produit inconnu', status: 404 };
  if (query.has('market') && !validMarket(query.get('market'))) {
    return { error: 'Marché invalide', status: 400 };
  }
  if (query.has('defaultMarket') && !validMarket(query.get('defaultMarket'))) {
    return { error: 'Marché par défaut invalide', status: 400 };
  }

  const theme = query.get('theme') ?? 'auto';
  if (theme !== 'auto' && !Object.hasOwn(calendar.themes, theme)) {
    return { error: 'Thème inconnu', status: 400 };
  }
  const color = query.get('color');
  if (color !== null && !/^#[0-9a-f]{6}$/i.test(color)) {
    return { error: 'Couleur invalide', status: 400 };
  }
  const format = query.get('format') ?? 'wide';
  if (format !== 'wide' && format !== 'square') {
    return { error: 'Format inconnu', status: 400 };
  }

  const languages = parseLanguageList(headers.get('accept-language'));
  const preferredLocale = languages[0];
  const market = validMarket(query.get('market'))
    ?? validMarket(headers.get('x-vercel-ip-country'))
    ?? languages.map(calendar.marketFromLocale).find(Boolean)
    ?? validMarket(query.get('defaultMarket'))
    ?? 'CA';
  const preferredLanguage = preferredLocale?.split('-')[0].toLowerCase();
  const language = Object.hasOwn(copy, preferredLanguage) ? preferredLanguage : fallbackLanguages[market] ?? 'en';
  const locale = language + '-' + market;
  const currency = calendar.currencyForMarket(market);
  const amount = query.get('p_' + currency);
  const price = amount && amount.length <= 14
    ? calendar.formatPrice({ [currency]: amount }, currency, locale, 'code')
    : null;
  const style = calendar.resolveTheme(now, theme, timeZone, color);
  const text = copy[language];

  return {
    id, format, market, currency, language, price, style,
    size: format === 'square' ? square : wide,
    themeText: translatedThemes[language]?.[style.id] ?? style.label,
    brand: product.brand,
    title: product.title,
    subtitle: product.copy[language] ?? product.copy.en,
    imageUrl: product.imageUrl,
    action: id === 'taktiboom' ? text.taktiboom : text.product,
    disclosure: text.disclosure,
    link: typeof product.link === 'string' ? product.link : product.link[language] ?? product.link.en,
  };
}
