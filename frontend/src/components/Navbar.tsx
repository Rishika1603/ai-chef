export default function Navbar() {
  return (
    <header className="fixed inset-x-0 top-0 z-50">
      <nav className="mx-auto mt-4 max-w-6xl px-4">
        <div className="glass-strong flex items-center justify-between rounded-2xl px-4 py-2.5">
          <a href="#top" className="flex items-center gap-2.5">
            <span className="shadow-glow grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-flame to-rose text-lg">
              🍳
            </span>
            <span className="leading-tight">
              <span className="font-display block text-lg font-semibold">AI Chef</span>
              <span className="block text-[9px] uppercase tracking-[0.3em] text-white/40">
                multi-agent kitchen
              </span>
            </span>
          </a>
          <div className="hidden items-center gap-1 md:flex">
            {[
              ['The agents', '#agents'],
              ['Plan a week', '#plan'],
              ['Pantry', '#pantry'],
            ].map(([label, href]) => (
              <a
                key={href}
                href={href}
                className="rounded-lg px-3 py-1.5 text-sm text-white/65 transition hover:bg-white/5 hover:text-white"
              >
                {label}
              </a>
            ))}
          </div>
          <a
            href="#plan"
            className="shadow-glow rounded-xl bg-gradient-to-r from-flame to-rose px-4 py-2 text-sm font-semibold text-white transition hover:brightness-110"
          >
            Generate plan
          </a>
        </div>
      </nav>
    </header>
  )
}
