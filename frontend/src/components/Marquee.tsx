const WORDS = [
  'Fresh',
  'Seasonal',
  'Zero-waste',
  'Meal-prepped',
  'Chef-approved',
  'Pantry-synced',
  'Diet-aware',
  '5-star flavors',
]

export default function Marquee() {
  const row = [...WORDS, ...WORDS]
  return (
    <div className="relative overflow-hidden border-y border-white/10 bg-white/[0.03] py-4 backdrop-blur-sm">
      <div className="animate-marquee flex w-max items-center gap-8">
        {row.map((w, i) => (
          <span key={i} className="flex items-center gap-8 whitespace-nowrap">
            <span className="text-sm uppercase tracking-[0.3em] text-white/40">{w}</span>
            <span className="text-gradient text-xs">✦</span>
          </span>
        ))}
      </div>
    </div>
  )
}
