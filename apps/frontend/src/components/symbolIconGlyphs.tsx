'use client';

export function GoldBiscuitGlyph({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill="#FEF3C7" stroke="#D97706" strokeWidth="1" />
      <polygon points="7,21 11,10 25,10 21,21" fill="#F59E0B" stroke="#92400E" strokeWidth="1.2" strokeLinejoin="round" />
      <polygon points="7,21 21,21 23,24 9,24" fill="#B45309" stroke="#78350F" strokeWidth="1" strokeLinejoin="round" />
      <polygon points="21,21 25,10 27,13 23,24" fill="#D97706" stroke="#78350F" strokeWidth="1" strokeLinejoin="round" />
      <polygon points="12,12 22,12 20,16 10,16" fill="#FDE68A" opacity="0.85" />
      <text x="16" y="19" textAnchor="middle" fontSize="6" fontWeight="800" fill="#78350F" fontFamily="monospace">AU</text>
    </svg>
  );
}

export function SilverBarGlyph({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill="#F4F4F5" stroke="#71717A" strokeWidth="1" />
      <polygon points="7,21 11,10 25,10 21,21" fill="#D4D4D8" stroke="#52525B" strokeWidth="1.2" strokeLinejoin="round" />
      <polygon points="7,21 21,21 23,24 9,24" fill="#71717A" stroke="#3F3F46" strokeWidth="1" strokeLinejoin="round" />
      <polygon points="12,12 22,12 20,16 10,16" fill="#FFFFFF" opacity="0.8" />
      <text x="16" y="19" textAnchor="middle" fontSize="6" fontWeight="800" fill="#27272A" fontFamily="monospace">AG</text>
    </svg>
  );
}

export function OilBarrelGlyph({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill="#F4F4F5" stroke="#27272A" strokeWidth="1" />
      <rect x="9" y="7" width="14" height="18" rx="2" fill="#18181B" />
      <line x1="8" y1="12" x2="24" y2="12" stroke="#F59E0B" strokeWidth="1.8" />
      <line x1="8" y1="20" x2="24" y2="20" stroke="#F59E0B" strokeWidth="1.8" />
      <path d="M16 13.5 C16 13.5 18.5 16 18.5 17.3 A2.5 2.5 0 0 1 13.5 17.3 C13.5 16 16 13.5 16 13.5 Z" fill="#FBBF24" />
    </svg>
  );
}

export function AgriGlyph({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill="#ECFDF5" stroke="#047857" strokeWidth="1" />
      <path d="M16 24 V10 M16 18 C11 18 10 13 10 13 C14 13 16 15 16 18 Z M16 14 C21 14 22 9 22 9 C18 9 16 11 16 14 Z" fill="#10B981" stroke="#065F46" strokeWidth="1.2" strokeLinejoin="round" />
    </svg>
  );
}

const CRYPTO_STYLES: Record<string, { bg: string; fg: string; text: string }> = {
  BTC: { bg: '#F7931A', fg: '#FFFFFF', text: '₿' },
  ETH: { bg: '#627EEA', fg: '#FFFFFF', text: 'Ξ' },
  SOL: { bg: '#18181B', fg: '#14F195', text: 'S' },
  XRP: { bg: '#0F172A', fg: '#FFFFFF', text: 'X' },
  ADA: { bg: '#0033AD', fg: '#FFFFFF', text: 'A' },
  DOGE: { bg: '#C2A633', fg: '#FFFFFF', text: 'Ð' },
};

export function CryptoGlyph({ code, size }: { code: string; size: number }) {
  const style = CRYPTO_STYLES[code] ?? { bg: '#18181B', fg: '#FFFFFF', text: code.slice(0, 2) };
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <circle cx="16" cy="16" r="14" fill={style.bg} />
      <circle cx="16" cy="16" r="11.5" fill="none" stroke={style.fg} strokeOpacity="0.35" strokeWidth="1" />
      <text x="16" y="20" textAnchor="middle" fontSize={style.text.length > 1 ? '10' : '13'} fontWeight="700" fill={style.fg} fontFamily="sans-serif">{style.text}</text>
    </svg>
  );
}

const CURRENCY_COLORS: Record<string, { bg: string; fg: string }> = {
  USD: { bg: '#1E3A8A', fg: '#FFFFFF' },
  EUR: { bg: '#1D4ED8', fg: '#FDE047' },
  GBP: { bg: '#991B1B', fg: '#FFFFFF' },
  JPY: { bg: '#FFFFFF', fg: '#BE123C' },
  CHF: { bg: '#DC2626', fg: '#FFFFFF' },
  CAD: { bg: '#B91C1C', fg: '#FFFFFF' },
  AUD: { bg: '#0F766E', fg: '#FFFFFF' },
  NZD: { bg: '#334155', fg: '#FFFFFF' },
  CNH: { bg: '#B91C1C', fg: '#FDE047' },
  SGD: { bg: '#E11D48', fg: '#FFFFFF' },
};

export function ForexGlyph({ base, quote, size }: { base: string; quote: string; size: number }) {
  const b = CURRENCY_COLORS[base] ?? { bg: '#27272A', fg: '#FFFFFF' };
  const q = CURRENCY_COLORS[quote] ?? { bg: '#52525B', fg: '#FFFFFF' };
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <circle cx="11.5" cy="13" r="9.5" fill={b.bg} stroke="#E4E4E7" strokeWidth="1" />
      <text x="11.5" y="15.5" textAnchor="middle" fontSize="6.5" fontWeight="700" fill={b.fg} fontFamily="monospace">{base.slice(0, 2)}</text>
      <circle cx="20.5" cy="19.5" r="9.5" fill={q.bg} stroke="#FFFFFF" strokeWidth="1.4" />
      <text x="20.5" y="22" textAnchor="middle" fontSize="6.5" fontWeight="700" fill={q.fg} fontFamily="monospace">{quote.slice(0, 2)}</text>
    </svg>
  );
}

export function MarketBadgeGlyph({ label, isIndex, size }: { label: string; isIndex: boolean; size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill={isIndex ? '#18181B' : '#F4F4F5'} stroke={isIndex ? '#18181B' : '#D4D4D8'} strokeWidth="1" />
      <text x="16" y="19" textAnchor="middle" fontSize="9.5" fontWeight="700" fill={isIndex ? '#FFFFFF' : '#18181B'} fontFamily="monospace">{label.slice(0, 3).toUpperCase()}</text>
    </svg>
  );
}
