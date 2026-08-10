import { motion } from 'framer-motion'
import { AGENTS, IS_DEMO } from '../shared'
import SectionHeading from './SectionHeading'

export default function Pipeline() {
  const reveal = (i: number) =>
    IS_DEMO
      ? { initial: false }
      : {
          initial: { opacity: 0, y: 30 },
          whileInView: { opacity: 1, y: 0 },
          viewport: { once: true, margin: '-60px' },
          transition: { delay: i * 0.12, duration: 0.6, ease: 'easeOut' as const },
        }

  return (
    <section id="agents" className="relative py-24">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <SectionHeading
          kicker="The crew"
          title={
            <>
              Four agents. <span className="text-shimmer italic">One mission.</span>
            </>
          }
          sub="Each specialist handles one leg of the journey — from routing your request to confirming the delivery at your door."
        />

        <div className="relative">
          {/* animated connector line (large screens) */}
          <svg
            className="pointer-events-none absolute inset-x-10 top-[3.4rem] hidden h-4 w-[calc(100%-5rem)] xl:block"
            viewBox="0 0 1000 16"
            preserveAspectRatio="none"
            aria-hidden
          >
            <line
              x1="0"
              y1="8"
              x2="1000"
              y2="8"
              stroke="rgba(255,255,255,0.18)"
              strokeWidth="2"
              strokeDasharray="5 9"
              className="animate-dash"
            />
          </svg>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            {AGENTS.map((a, i) => (
              <motion.div
                key={a.id}
                {...reveal(i)}
                className="agent-card glass glass-hover group relative overflow-hidden rounded-3xl p-6"
              >
                <div
                  className="absolute -right-12 -top-12 h-32 w-32 rounded-full opacity-25 blur-2xl transition-opacity duration-300 group-hover:opacity-60"
                  style={{ background: a.color }}
                />
                <div className="relative flex items-start justify-between">
                  <div
                    className="grid h-12 w-12 place-items-center rounded-2xl border text-2xl"
                    style={{
                      borderColor: `${a.color}55`,
                      background: `${a.color}1a`,
                      boxShadow: `0 0 30px -10px ${a.color}`,
                    }}
                  >
                    {a.emoji}
                  </div>
                  <span className="font-mono text-xs text-white/25">0{i + 1}</span>
                </div>
                <h3 className="font-display relative mt-5 text-xl font-semibold">{a.name}</h3>
                <p className="relative mt-2 text-sm leading-relaxed text-white/55">{a.role}</p>
                <div className="relative mt-4 flex flex-wrap gap-1.5">
                  {a.tags.map((t) => (
                    <span
                      key={t}
                      className="rounded-full border border-white/10 bg-white/5 px-2 py-0.5 text-[11px] text-white/50"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}
