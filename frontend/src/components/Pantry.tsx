import { useCallback, useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { Plus, RefreshCw } from 'lucide-react'
import { addPantryItem, fetchPantry, type PantryEntry } from '../api'
import { IS_DEMO } from '../shared'
import SectionHeading from './SectionHeading'

const PANTRY_ICONS: Record<string, string> = {
  eggs: '🥚',
  milk: '🥛',
  flour: '🌾',
}

export default function Pantry() {
  const [pantry, setPantry] = useState<PantryEntry | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [newItem, setNewItem] = useState('')
  const [adding, setAdding] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setPantry(await fetchPantry())
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load pantry')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  /* the Shopper's delivery restocks the pantry — refresh when it happens */
  useEffect(() => {
    const onUpdate = () => load()
    window.addEventListener('pantry-updated', onUpdate)
    return () => window.removeEventListener('pantry-updated', onUpdate)
  }, [load])

  const addItem = async () => {
    const name = newItem.trim()
    if (!name || adding) return
    setAdding(true)
    setError('')
    try {
      setPantry(await addPantryItem(name))
      setNewItem('')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to add item')
    } finally {
      setAdding(false)
    }
  }

  const reveal = (i: number) =>
    IS_DEMO
      ? { initial: false }
      : {
          initial: { opacity: 0, y: 18 },
          whileInView: { opacity: 1, y: 0 },
          viewport: { once: true },
          transition: { delay: i * 0.08, duration: 0.45, ease: 'easeOut' as const },
        }

  const entries = Object.entries(pantry ?? {})

  return (
    <section id="pantry" className="relative pb-28 pt-4">
      <div className="mx-auto max-w-5xl px-4 sm:px-6">
        <SectionHeading
          kicker="Inventory"
          title={
            <>
              Your pantry, <span className="text-shimmer italic">always in sync</span>
            </>
          }
          sub="The InventoryChecker compares every recipe ingredient against this live snapshot before anything reaches your grocery list."
        />

        <motion.div
          {...(IS_DEMO
            ? { initial: false }
            : {
                initial: { opacity: 0, y: 30 },
                whileInView: { opacity: 1, y: 0 },
                viewport: { once: true, margin: '-60px' },
                transition: { duration: 0.6, ease: 'easeOut' },
              })}
          className="glass-strong rounded-[2rem] p-6 md:p-8"
        >
          <div className="mb-6 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <span className="h-2 w-2 animate-pulse rounded-full bg-mint shadow-[0_0_10px_rgba(74,222,128,0.8)]" />
              <p className="text-sm text-white/60">
                {pantry ? `${entries.length} items in stock` : 'Syncing pantry…'}
              </p>
            </div>
            <button
              onClick={load}
              disabled={loading}
              className="glass glass-hover inline-flex items-center gap-2 rounded-xl px-3 py-1.5 text-xs text-white/70"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>

          {error && <p className="mb-4 text-sm text-rose">{error}</p>}

          {loading && !pantry ? (
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
              {[0, 1, 2].map((i) => (
                <div key={i} className="glass h-24 animate-pulse rounded-2xl" />
              ))}
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
              {entries.map(([name, qty], i) => (
                <motion.div
                  key={name}
                  {...reveal(i)}
                  className="glass glass-hover flex items-center gap-4 rounded-2xl p-4"
                >
                  <span className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-white/10 text-2xl">
                    {PANTRY_ICONS[name] ?? '🧺'}
                  </span>
                  <div className="min-w-0">
                    <p className="truncate font-semibold capitalize">{name}</p>
                    <p className="text-xs text-white/45">×{qty} in stock</p>
                  </div>
                </motion.div>
              ))}
            </div>
          )}

          <p className="mt-6 text-center text-[11px] text-white/30">
            Live snapshot — items arrive here automatically when the Shopper's delivery lands,
            or add one manually below.
          </p>

          <form
            onSubmit={(e) => {
              e.preventDefault()
              addItem()
            }}
            className="mx-auto mt-4 flex max-w-md gap-2"
          >
            <input
              value={newItem}
              onChange={(e) => setNewItem(e.target.value)}
              placeholder="e.g. spinach"
              className="glass w-full rounded-xl px-4 py-2.5 text-sm text-white placeholder:text-white/30 focus:outline-none focus:ring-1 focus:ring-flame/50"
            />
            <button
              type="submit"
              disabled={adding || !newItem.trim()}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-gradient-to-r from-flame to-rose px-4 py-2.5 text-sm font-semibold text-white transition hover:brightness-110 disabled:opacity-50"
            >
              <Plus className="h-4 w-4" /> Add
            </button>
          </form>
        </motion.div>
      </div>
    </section>
  )
}
