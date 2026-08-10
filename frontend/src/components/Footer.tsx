import { AGENTS } from '../shared'

export default function Footer() {
  return (
    <footer className="border-t border-white/10 bg-white/[0.02] py-10 backdrop-blur-sm">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="flex flex-col items-center gap-6 md:flex-row md:justify-between">
          <div className="flex items-center gap-2.5">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-gradient-to-br from-flame to-rose text-base">
              🍳
            </span>
            <div className="leading-tight">
              <p className="font-display font-semibold">AI Chef</p>
              <p className="text-[10px] uppercase tracking-[0.3em] text-white/35">
                multi-agent kitchen
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-2">
            {AGENTS.map((a) => (
              <span
                key={a.id}
                className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-white/50"
              >
                {a.emoji} {a.name}
              </span>
            ))}
          </div>

          <p className="text-xs text-white/35">
            FastAPI · React · Tailwind · PostgreSQL · Docker
          </p>
        </div>
        <p className="mt-8 text-center text-[11px] text-white/25">
          © {new Date().getFullYear()} AI Chef — autonomous meal planning demo. Orders are mocked.
        </p>
      </div>
    </footer>
  )
}
