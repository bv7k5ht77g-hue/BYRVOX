(function () {
  "use strict";

  const themes = Object.freeze(Object.fromEntries([
    ["classic", "Signature", "#102126", "#FFFFFF", "#73E6D1", "#193942"],
    ["christmas", "Noël", "#142B24", "#FFF9E9", "#FFDC95", "#234435"],
    ["new-year", "Nouvel An", "#191A36", "#FFF7E4", "#FFD781", "#323354"],
    ["valentine", "Saint-Valentin", "#511C38", "#FFF4F8", "#FFBBD3", "#742F52"],
    ["easter", "Pâques", "#E8E1FA", "#281549", "#5B299F", "#D8CDF4"],
    ["spring", "Printemps", "#DFEEDD", "#1D4027", "#315D3B", "#CDDFC8"],
    ["summer", "Été", "#FDE5B7", "#3B280B", "#914300", "#FACF8B"],
    ["fall", "Automne", "#481F19", "#FFF4E2", "#FFD197", "#6B3225"],
    ["winter", "Hiver", "#132D46", "#F4FAFF", "#ACE4FF", "#214462"],
  ].map(([id, label, bg, text, accent, fill]) => [
    id, Object.freeze({ id, label, bg, text, accent, fill }),
  ])));

  const markets = Object.freeze({
    CA: "CAD", US: "USD", FR: "EUR", HT: "HTG", GB: "GBP", DO: "DOP",
    DE: "EUR", ES: "EUR", IT: "EUR", BE: "EUR", NL: "EUR", IE: "EUR",
    PT: "EUR", GP: "EUR", MQ: "EUR", CH: "CHF", BR: "BRL", MX: "MXN",
    AU: "AUD", NZ: "NZD", JM: "JMD", CL: "CLP", CN: "CNY", JP: "JPY", KR: "KRW",
  });
  const currencies = new Set(Object.values(markets));
  const millisecondsPerDay = 86_400_000;

  function calendarDate(date, timeZone) {
    if (typeof date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(date)) {
      const parsed = new Date(date + "T00:00:00Z");
      if (!Number.isFinite(parsed.getTime()) || parsed.toISOString().slice(0, 10) !== date) {
        throw new RangeError("Date du calendrier invalide");
      }
      const [year, month, day] = date.split("-").map(Number);
      return { year, month, day };
    }
    const timestamp = date instanceof Date ? date : new Date(date);
    if (!Number.isFinite(timestamp.getTime())) {
      throw new RangeError("Date du calendrier invalide");
    }
    const formatter = new Intl.DateTimeFormat("en-CA", {
      day: "numeric", month: "numeric", year: "numeric", timeZone,
    });
    return Object.fromEntries(
      formatter.formatToParts(timestamp)
        .filter(({ type }) => type !== "literal")
        .map(({ type, value }) => [type, Number(value)]),
    );
  }

  function easterDate(year) {
    // Gregorian computus (Meeus/Jones/Butcher).
    const lunarCycle = year % 19;
    const century = Math.floor(year / 100);
    const yearInCentury = year % 100;
    const leapCenturies = Math.floor(century / 4);
    const solarCorrection = Math.floor((century + 8) / 25);
    const lunarCorrection = Math.floor((century - solarCorrection + 1) / 3);
    const epact = (19 * lunarCycle + century - leapCenturies - lunarCorrection + 15) % 30;
    const weekdays = (32 + 2 * (century % 4) + 2 * Math.floor(yearInCentury / 4)
      - epact - yearInCentury % 4) % 7;
    const correction = Math.floor((lunarCycle + 11 * epact + 22 * weekdays) / 451);
    const date = epact + weekdays - 7 * correction + 114;
    return Date.UTC(year, Math.floor(date / 31) - 1, date % 31 + 1);
  }

  function automaticTheme({ year, month, day }) {
    if (month === 12) return day <= 25 ? "christmas" : "new-year";
    if (month === 1 && day <= 7) return "new-year";
    if (month === 2 && day <= 14) return "valentine";

    const dayNumber = Date.UTC(year, month - 1, day);
    const easter = easterDate(year);
    if (dayNumber >= easter - 14 * millisecondsPerDay && dayNumber <= easter) {
      return "easter";
    }

    if (month < 3) return "winter";
    if (month < 6) return "spring";
    if (month < 9) return "summer";
    return "fall";
  }

  function rgbValues(hex) {
    return hex.slice(1).match(/.{2}/g).map((pair) => Number.parseInt(pair, 16));
  }

  function relativeLuminance(hex) {
    const [red, green, blue] = rgbValues(hex).map((value) => {
      const channel = value / 255;
      return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  }

  function blendHex(background, foreground, weight) {
    const front = rgbValues(foreground);
    const blend = rgbValues(background).map((value, index) =>
      Math.round(value * (1 - weight) + front[index] * weight).toString(16).padStart(2, "0"),
    );
    return "#" + blend.join("").toUpperCase();
  }

  function resolveTheme(date = new Date(), mode = "auto", timeZone = "America/Toronto", customColor) {
    const themeId = mode === "auto" ? automaticTheme(calendarDate(date, timeZone)) : mode;
    const palette = Object.hasOwn(themes, themeId) ? themes[themeId] : themes.classic;
    if (typeof customColor !== "string" || !/^#[\dA-Fa-f]{6}$/.test(customColor)) return palette;

    const bg = customColor.toUpperCase();
    const luminance = relativeLuminance(bg);
    const blackContrast = (luminance + 0.05) / 0.05;
    const whiteContrast = 1.05 / (luminance + 0.05);
    const text = blackContrast >= whiteContrast ? "#000000" : "#FFFFFF";
    return { ...palette, bg, text, accent: text, fill: blendHex(bg, text, 0.08) };
  }

  function currencyForMarket(market) {
    const key = typeof market === "string" ? market.trim().toUpperCase() : "";
    return Object.hasOwn(markets, key) ? markets[key] : null;
  }

  function marketFromLocale(locale) {
    try {
      // Explicit region subtags keep a language preference from guessing a market.
      const region = new Intl.Locale(locale).region ?? null;
      return currencyForMarket(region) ? region : null;
    } catch {
      return null;
    }
  }

  function formatPrice(amounts, currency, locale = "fr-CA", currencyDisplay = "symbol") {
    if (!currencies.has(currency) || !amounts || !Object.hasOwn(amounts, currency)) return null;
    const value = amounts[currency];
    if (typeof value !== "string" && typeof value !== "number") return null;
    const normalized = String(value).trim().replace(",", ".");
    if (!/^\d{1,9}(?:\.\d+)?$/.test(normalized)) return null;

    try {
      const formatter = new Intl.NumberFormat(locale, { style: "currency", currency, currencyDisplay });
      const precision = formatter.resolvedOptions().maximumFractionDigits;
      const fraction = normalized.split(".")[1] ?? "";
      if (fraction.replace(/0+$/, "").length > precision) return null;
      return formatter.format(Number(normalized));
    } catch {
      return null;
    }
  }

  const api = Object.freeze({
    themes, markets, resolveTheme, currencyForMarket, marketFromLocale, formatPrice,
  });
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else window.RockhavenCampaign = api;
}());
