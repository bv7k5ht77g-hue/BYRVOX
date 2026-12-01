import { ImageResponse } from '@vercel/og';
import { createElement as h } from 'react';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { buildCampaign, fixedProduct } from '../lib/campaign.mjs';
import { getAguavaImage, getAguavaProduct, validProductId } from '../lib/aguava-catalogue.mjs';

const policies = {
  'cache-control': 'private, no-store, max-age=0',
  'cdn-cache-control': 'no-store',
  'vercel-cdn-cache-control': 'no-store',
  'vary': 'Accept-Language, X-Vercel-IP-Country',
  'x-content-type-options': 'nosniff',
  'cross-origin-resource-policy': 'cross-origin',
  'x-robots-tag': 'noindex',
};

const badge = (value, style) => h('div', {
  style: {
    display: 'flex', alignItems: 'center', borderRadius: 999,
    backgroundColor: style.accent, color: style.bg, fontWeight: 700,
    padding: '8px 17px', letterSpacing: 1.2, fontSize: 14,
  },
}, value);

const pictures = new Map();

function localPicture(id) {
  if (!pictures.has(id)) {
    const image = readFileSync(join(process.cwd(), 'assets', id + '.png'));
    const ratio = image.readUInt32BE(16) / image.readUInt32BE(20);
    pictures.set(id, { ratio, src: 'data:image/png;base64,' + image.toString('base64') });
  }
  return pictures.get(id);
}

function picture(asset, layout) {
  if (!asset) return null;
  const { ratio, src } = asset;
  const bounds = layout === 'square' ? { width: 630, height: 425 } : { width: 350, height: 285 };
  const width = Math.min(bounds.width, bounds.height * ratio);
  return h('img', { src, width, height: width / ratio, alt: '' });
}

function advertisingImage(view, asset) {
  const { style, size } = view;
  const isSquare = view.format === 'square';
  const image = picture(asset, view.format);
  const longTitle = view.title.length > 42;
  return h('div', {
    style: {
      display: 'flex', flexDirection: 'column', color: style.text, backgroundColor: style.bg,
      width: size.width, height: size.height, padding: isSquare ? 60 : '29px 43px',
      overflow: 'hidden', position: 'relative', fontFamily: 'sans-serif',
    },
  },
  h('div', {
    style: {
      display: 'flex', position: 'absolute', right: -80, bottom: -280,
      backgroundColor: style.fill, width: isSquare ? 1040 : 760,
      height: isSquare ? 1000 : 660, borderRadius: 999,
    },
  }),
  h('div', { style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between' } },
    h('div', { style: { display: 'flex', color: style.accent, fontSize: isSquare ? 30 : 21, fontWeight: 700, letterSpacing: 3 } }, view.brand),
    badge(view.disclosure, style),
  ),
  h('div', {
    style: {
      display: 'flex', flexDirection: isSquare ? 'column-reverse' : 'row',
      alignItems: isSquare ? 'stretch' : 'center', justifyContent: 'space-between',
      flex: 1, gap: isSquare ? 23 : 22,
    },
  },
    h('div', {
      style: {
        display: 'flex', flexDirection: 'column', gap: isSquare ? 19 : 11,
        width: isSquare || !image ? '100%' : 662,
      },
    },
      h('div', { style: { display: 'flex', fontWeight: 900, fontSize: longTitle ? (isSquare ? 62 : 43) : (isSquare ? 82 : 56), letterSpacing: -1.5, lineHeight: 1.04 } }, view.title),
      h('div', { style: { display: 'flex', fontSize: isSquare ? 35 : 25 } }, view.subtitle),
      h('div', { style: { display: 'flex', alignItems: 'center', gap: isSquare ? 27 : 20, marginTop: 9 } },
        h('div', {
          style: {
            display: 'flex', alignItems: 'center', borderRadius: 999,
            color: style.bg, backgroundColor: style.accent,
            padding: isSquare ? '17px 28px' : '12px 21px',
            fontSize: isSquare ? 29 : 20, fontWeight: 700,
          },
        }, view.action),
        view.price ? h('div', { style: { display: 'flex', fontSize: isSquare ? 42 : 28, fontWeight: 700 } }, view.price) : null,
      ),
    ),
    image ? h('div', {
      style: {
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        width: isSquare ? '100%' : 389, height: isSquare ? 495 : 303,
        backgroundColor: style.fill, borderRadius: isSquare ? 34 : 22,
      },
    }, image) : null,
  ),
  h('div', {
    style: {
      display: 'flex', alignItems: 'center', fontSize: isSquare ? 22 : 15,
      color: style.accent, fontWeight: 700, letterSpacing: 1.2, marginTop: isSquare ? 19 : 0,
    },
  }, view.themeText),
  );
}

async function fetch(request) {
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return new Response('Méthode non autorisée', { status: 405, headers: { ...policies, allow: 'GET, HEAD' } });
  }

  const url = new URL(request.url);
  if (url.search.length > 2048) return new Response('Paramètres trop longs', { status: 414, headers: policies });

  const id = url.searchParams.get('product') ?? 'altiere-ph9-750';
  const local = fixedProduct(id);
  let catalogueProduct = null;
  if (!local && validProductId(id)) {
    try {
      catalogueProduct = await getAguavaProduct(id);
    } catch {
      return new Response('Catalogue AGUAVA indisponible', { status: 503, headers: policies });
    }
  }
  const campaign = buildCampaign(url, request.headers, new Date(), catalogueProduct);
  if (campaign.error) return new Response(campaign.error, { status: campaign.status, headers: policies });

  const responseHeaders = {
    ...policies,
    'content-type': 'image/png',
    'content-language': campaign.language,
    'x-rockhaven-market': campaign.market,
    'x-rockhaven-currency': campaign.currency,
    'x-rockhaven-theme': campaign.style.id,
    'x-rockhaven-price': campaign.price ? 'configured' : 'hidden',
  };
  if (request.method === 'HEAD') return new Response(null, { headers: responseHeaders });

  const asset = local ? localPicture(id) : await getAguavaImage(campaign.imageUrl);
  return new ImageResponse(advertisingImage(campaign, asset), { ...campaign.size, headers: responseHeaders });
}

export default { fetch };
