export default function DeltaExchangeMark({ className = 'h-5 w-5' }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 32 32" role="img" aria-label="Delta Exchange">
      <path d="M16 3 29 27H3L16 3Z" fill="#111827" />
      <path d="m16 9 7.5 14h-15L16 9Z" fill="#f97316" />
    </svg>
  );
}
