const origin = 'https://aguava.world';
const catalogueUrl = origin + '/api/catalogue';
const catalogueLimit = 2_000_000;
const imageLimit = 3_000_000;
const catalogueTtl = 60_000;
const productId = /^[a-z0-9][a-z0-9-]{1,159}$/;
const imageTypes = {
  'image/png': 'png',
  'image/jpeg': 'jpeg',
  'image/webp': 'webp',
};

export function validProductId(id) {
  return typeof id === 'string' && productId.test(id);
}

function aguavaImageUrl(value) {
  if (typeof value !== 'string' || !/^https:\/\/aguava\.world\/assets\/[\w./-]+\.(?:png|jpe?g|webp)$/i.test(value)) return null;
  if (value.split('/').some(segment => segment === '.' || segment === '..')) return null;
  const parsed = new URL(value);
  return parsed.origin === origin && parsed.pathname.startsWith('/assets/') ? parsed.href : null;
}

async function readBytes(response, limit) {
  const declared = Number(response.headers.get('content-length') ?? 0);
  if (declared > limit || !response.body) throw new Error('Invalid asset size');
  const chunks = [];
  const reader = response.body.getReader();
  try {
    let size = 0;
    while (true) {
      const { done, value } = await reader.read();
      if (done) return Buffer.concat(chunks, size);
      size += value.byteLength;
      if (size > limit) {
        await reader.cancel();
        throw new Error('Invalid asset size');
      }
      chunks.push(Buffer.from(value));
    }
  } finally {
    reader.releaseLock();
  }
}

function cleanText(value, limit) {
  return typeof value === 'string' ? Array.from(value.replace(/\s+/gu, ' ').trim()).slice(0, limit).join('') : '';
}

async function loadCatalogue(fetcher) {
  const response = await fetcher(catalogueUrl, {
    headers: { Accept: 'application/json' },
    redirect: 'error',
    signal: AbortSignal.timeout(5_000),
  });
  if (!response.ok || !/^application\/json(?:;|$)/i.test(response.headers.get('content-type') ?? '')) {
    throw new Error('Catalogue unavailable');
  }
  const catalogue = JSON.parse(await readBytes(response, catalogueLimit));
  if (!Array.isArray(catalogue.products)) throw new Error('Catalogue unavailable');
  return new Map(catalogue.products.flatMap(item => {
    if (!item || !validProductId(item.id) || item.visible !== true || item.promotionAllowed !== true || item.ageRestricted) return [];
    const image = aguavaImageUrl(item.image);
    const title = cleanText(item.name, 95);
    if (!image || !title) return [];
    const subtitle = [cleanText(item.brand, 50), cleanText(item.format, 45)].filter(Boolean).join(' · ');
    return [[item.id, {
      brand: 'AGUAVA',
      title,
      copy: { fr: subtitle, en: subtitle, es: subtitle },
      link: {
        fr: origin + '/fr/produits/' + item.id,
        en: origin + '/en/produits/' + item.id,
      },
      imageUrl: image,
    }]];
  }));
}

let cachedCatalogue;
let catalogueRequest;

export async function getAguavaProduct(id, fetcher = globalThis.fetch) {
  if (!validProductId(id)) return null;
  if (fetcher !== globalThis.fetch) return (await loadCatalogue(fetcher)).get(id) ?? null;
  if (cachedCatalogue?.expires > Date.now()) return cachedCatalogue.products.get(id) ?? null;
  catalogueRequest ??= loadCatalogue(fetcher).then(products => {
    cachedCatalogue = { products, expires: Date.now() + catalogueTtl };
    return products;
  }).finally(() => { catalogueRequest = undefined; });
  return (await catalogueRequest).get(id) ?? null;
}

export async function getAguavaImage(candidate, fetcher = globalThis.fetch) {
  const url = aguavaImageUrl(candidate);
  if (!url) return null;
  try {
    const response = await fetcher(url, {
      headers: { Accept: Object.keys(imageTypes).join(', ') },
      redirect: 'error',
      signal: AbortSignal.timeout(5_000),
    });
    const mime = response.headers.get('content-type')?.split(';')[0].trim().toLowerCase();
    if (!response.ok || !Object.hasOwn(imageTypes, mime)) return null;
    const image = await readBytes(response, imageLimit);
    const { default: sharp } = await import('sharp');
    const pipeline = sharp(image, { limitInputPixels: 12_000_000, failOn: 'error' });
    const { width, height, format, pages = 1 } = await pipeline.metadata();
    if (format !== imageTypes[mime] || !width || !height || width > 4096 || height > 4096 || pages !== 1) return null;
    const { data, info } = await pipeline.resize(640, 640, { fit: 'inside', withoutEnlargement: true }).png().toBuffer({ resolveWithObject: true });
    return { src: 'data:image/png;base64,' + data.toString('base64'), ratio: info.width / info.height };
  } catch {
    return null;
  }
}
