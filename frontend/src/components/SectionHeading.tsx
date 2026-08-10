import { motion } from 'framer-motion'
import { IS_DEMO } from '../shared'

interface SectionHeadingProps {
  kicker: string
  title: React.ReactNode
  sub?: string
}

export default function SectionHeading({ kicker, title, sub }: SectionHeadingProps) {
  return (
    <motion.div
      {...(IS_DEMO
        ? { initial: false }
        : {
            initial: { opacity: 0, y: 28 },
            whileInView: { opacity: 1, y: 0 },
            viewport: { once: true, margin: '-80px' },
            transition: { duration: 0.6, ease: 'easeOut' },
          })}
      className="mx-auto mb-12 max-w-2xl text-center"
    >
      <span className="glass inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-[11px] uppercase tracking-[0.3em] text-white/60">
        {kicker}
      </span>
      <h2 className="font-display mt-5 text-4xl leading-tight text-white md:text-5xl">
        {title}
      </h2>
      {sub && <p className="mt-4 text-white/55">{sub}</p>}
    </motion.div>
  )
}
