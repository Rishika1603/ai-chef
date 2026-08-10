import { useEffect, useRef, useState } from 'react'
import { motion, useInView } from 'framer-motion'
import { ArrowRight, Sparkles } from 'lucide-react'
import { IS_DEMO } from '../shared'

function CountUp({ to, suffix = '' }: { to: number; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null)
  const inView = useInView(ref, { once: true })
  const [val, setVal] = useState(0)

  useEffect(() => {
    if (!inView) return
    const start = performance.now()
    const duration = 1300
    let raf = 0
    const tick = (now: number) => {
      const p = Math.min(1, (now - start) / duration)
      setVal(Math.round(to * (1 - Math.pow(1 - p, 3))))
      if (p < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [inView, to])

  return (
    <span ref={ref}>
      {val}
      {suffix}
    </span>
  )
}

const STATS = [
  { to: 7, suffix: '', label: 'days planned in one click' },
  { to: 5, suffix: '', label: 'specialist agents' },
  { to: 40, suffix: '+', label: 'recipes in the DB' },
  { to: 3, suffix: 's', label: 'request → order' },
]

export default function Hero() {
  const reveal = (delay: number) =>
    IS_DEMO
      ? { initial: false }
      : {
          initial: { opacity: 0, y: 26 },
          animate: { opacity: 1, y: 0 },
          transition: { delay, duration: 0.7, ease: 'easeOut' as const },
        }

  return (
    <section className="relative flex min-h-[94vh] items-center overflow-hidden">
      {/* rotating light arc */}
      <div
        className="animate-spin-slow pointer-events-none absolute left-1/2 top-1/2 h-[46rem] w-[46rem] -translate-x-1/2 -translate-y-1/2 opacity-70"
        style={{
          background:
            'conic-gradient(from 0deg, transparent 0 68%, rgba(255,138,61,0.55) 84%, rgba(167,139,250,0.4) 92%, transparent 100%)',
          maskImage: 'radial-gradient(closest-side, transparent 62%, black 100%)',
          WebkitMaskImage: 'radial-gradient(closest-side, transparent 62%, black 100%)',
        }}
      />

      {/* floating glass cards */}
      <div className="animate-float pointer-events-none absolute left-[4%] top-[22%] hidden xl:block">
        <div className="glass rounded-2xl p-4">
          <div className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-mint/15 text-xl">🥑</span>
            <div>
              <p className="text-sm font-semibold">Pantry synced</p>
              <p className="flex items-center gap-1.5 text-xs text-white/45">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-mint" /> 3 items tracked
              </p>
            </div>
          </div>
        </div>
      </div>
      <div className="animate-float-slow pointer-events-none absolute right-[5%] top-[30%] hidden xl:block">
        <div className="glass rounded-2xl p-4">
          <div className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-flame/15 text-xl">🛒</span>
            <div>
              <p className="text-sm font-semibold">Order placed</p>
              <p className="font-mono text-xs text-white/45">ord-9f3a2b1c4d</p>
            </div>
          </div>
        </div>
      </div>

      <div className="relative mx-auto w-full max-w-5xl px-4 pb-24 pt-36 text-center sm:px-6">
        <motion.div {...reveal(0)}>
          <span className="glass inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-xs text-white/70">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-flame shadow-[0_0_10px_rgba(255,138,61,0.9)]" />
            Four agents. One kitchen.
          </span>
        </motion.div>

        <motion.h1
          {...reveal(0.12)}
          className="font-display mt-7 text-5xl font-semibold leading-[1.04] text-white sm:text-6xl md:text-7xl"
        >
          Dinner plans that
          <br />
          <span className="text-shimmer italic">think ahead.</span>
        </motion.h1>

        <motion.p {...reveal(0.24)} className="mx-auto mt-6 max-w-xl text-lg text-white/55">
          AI Chef is a multi-agent kitchen — it plans your week around your diet, checks what's
          already in your pantry, and places the grocery order for everything missing.
        </motion.p>

        <motion.div {...reveal(0.36)} className="mt-9 flex flex-wrap items-center justify-center gap-4">
          <a
            href="#plan"
            className="shadow-glow group inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-flame to-rose px-7 py-3.5 font-semibold text-white transition hover:scale-[1.03] hover:brightness-110"
          >
            <Sparkles className="h-5 w-5" />
            Plan my week
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
          </a>
          <a
            href="#agents"
            className="glass glass-hover inline-flex items-center gap-2 rounded-2xl px-7 py-3.5 font-semibold text-white/80"
          >
            Meet the agents
          </a>
        </motion.div>

        <motion.div
          {...reveal(0.5)}
          className="mx-auto mt-14 grid max-w-2xl grid-cols-2 gap-3 sm:grid-cols-4"
        >
          {STATS.map((s) => (
            <div key={s.label} className="glass rounded-2xl px-3 py-4">
              <p className="font-display text-3xl font-semibold text-gradient">
                <CountUp to={s.to} suffix={s.suffix} />
              </p>
              <p className="mt-1 text-[11px] uppercase tracking-wider text-white/40">{s.label}</p>
            </div>
          ))}
        </motion.div>
      </div>

      {/* scroll cue */}
      <motion.a
        href="#agents"
        aria-label="Scroll to agents"
        {...(IS_DEMO ? { initial: false } : { initial: { opacity: 0 }, animate: { opacity: 1 }, transition: { delay: 1.1 } })}
        className="absolute bottom-6 left-1/2 -translate-x-1/2"
      >
        <span className="flex h-10 w-6 items-start justify-center rounded-full border border-white/20 p-1.5">
          <motion.span
            animate={{ y: [0, 10, 0] }}
            transition={{ repeat: Infinity, duration: 1.6 }}
            className="h-2 w-1 rounded-full bg-flame"
          />
        </span>
      </motion.a>
    </section>
  )
}
