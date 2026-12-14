'use client';

import {
  AgriGlyph,
  CryptoGlyph,
  ForexGlyph,
  GoldBiscuitGlyph,
  MarketBadgeGlyph,
  OilBarrelGlyph,
  SilverBarGlyph,
} from './symbolIconGlyphs';

const CURRENCIES = new Set(['USD', 'EUR', 'GBP', 'JPY', 'CHF', 'CAD', 'AUD', 'NZD', 'CNH', 'SGD', 'NOK', 'SEK', 'DKK', 'HKD', 'PLN', 'HUF', 'TRY', 'ZAR', 'MXN']);
const CRYPTOS = ['BTC', 'ETH', 'SOL', 'XRP', 'ADA', 'DOGE', 'DOT', 'LINK', 'AVAX', 'LTC', 'MATIC', 'UNI', 'AAVE', 'ATOM', 'NEAR', 'SHIB', 'APT', 'ARB', 'OP', 'BCH', 'ETC', 'XLM'];

export function normalizeSymbolRoot(symbol: string): string {
  return symbol.trim().replace(/(\.i#|\.pro|_i|#)$/i, '');
}

export function classifySymbol(symbol: string): { category: string; root: string } {
  const root = normalizeSymbolRoot(symbol);
  const upper = root.toUpperCase();
  if (upper.includes('GOLD') || upper.startsWith('XAU') || upper.startsWith('GAU')) {
    return { category: 'Gold', root };
  }
  if (upper.includes('SILVER') || upper.startsWith('XAG')) {
    return { category: 'Silver', root };
  }
  if (upper.startsWith('XPT') || upper.startsWith('XPD') || upper.startsWith('PLAT') || upper.startsWith('PALL') || upper.startsWith('HGCOP')) {
    return { category: 'Metal', root };
  }
  if (upper.startsWith('OIL') || upper.startsWith('BRENT') || upper.startsWith('NGAS') || upper.startsWith('GSOIL')) {
    return { category: 'Energy', root };
  }
  if (['CORN', 'WHEAT', 'COFFE', 'COCOA', 'SUGAR', 'COTTO', 'SBEAN'].some((c) => upper.startsWith(c))) {
    return { category: 'Commodity', root };
  }
  if (CRYPTOS.some((coin) => upper.startsWith(coin))) {
    return { category: 'Crypto', root };
  }
  if (upper.length >= 6 && CURRENCIES.has(upper.slice(0, 3)) && CURRENCIES.has(upper.slice(3, 6))) {
    return { category: 'Forex', root };
  }
  if (symbol.includes('Cash') || symbol.includes('INDX') || /^(US30|US100|US500|US2000|GER40|UK100|JP225|EU50|FRA40|HK50|VIX|USDX)/i.test(upper)) {
    return { category: 'Index', root };
  }
  return { category: 'Equity', root };
}

export function SymbolIcon({ symbol, size = 30 }: { symbol: string; size?: number }) {
  const { category, root } = classifySymbol(symbol);
  const upper = root.toUpperCase();
  if (category === 'Gold') return <GoldBiscuitGlyph size={size} />;
  if (category === 'Silver' || category === 'Metal') return <SilverBarGlyph size={size} />;
  if (category === 'Energy') return <OilBarrelGlyph size={size} />;
  if (category === 'Commodity') return <AgriGlyph size={size} />;
  if (category === 'Crypto') {
    const coin = CRYPTOS.find((c) => upper.startsWith(c)) ?? upper.slice(0, 3);
    return <CryptoGlyph code={coin} size={size} />;
  }
  if (category === 'Forex') {
    return <ForexGlyph base={upper.slice(0, 3)} quote={upper.slice(3, 6)} size={size} />;
  }
  return <MarketBadgeGlyph label={root} isIndex={category === 'Index'} size={size} />;
}
