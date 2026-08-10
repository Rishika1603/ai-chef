import { useCallback, useEffect, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import {
  CheckCircle2,
  Loader2,
  PackageSearch,
  RefreshCw,
  ShoppingCart,
  Sparkles,
} from 'lucide-react'
import { fetchPlan, type Meal, type OrderResult, type PlanResponse } from '../api'
import { AGENTS, DIETS, IS_DEMO } from '../shared'
import SectionHeading from './SectionHeading'

const STEP_MS = 850
type Phase = 'idle' | 'working' | 'done' | 'error'

/* ---------- demo fixtures (used only with ?demo for screenshots) ---------- */
const SAMPLE_MISSING = [
  'garlic', 'olive oil', 'lemon', 'parsley', 'rice', 'spinach', 'tomatoes',
  'soy sauce', 'broccoli', 'dill', 'butter', 'potatoes', 'black beans',
  'avocado', 'cilantro', 'salsa',
]
const SAMPLE_ORDER: OrderResult = {
  status: 'confirmed',
  order_id: 'ord-9f3a2b1c4d',
  ingredients: SAMPLE_MISSING,
  message: 'Your order has been placed. A confirmation email will be sent.',
}
const SAMPLE_PLAN: PlanResponse = {
  agent: 'MenuPlanner',
  model: 'llama-3.3-70b-versatile',
  validation: { passed: true, issues: [], attempts: 1, critique: null },
  plan: [
    { day: 1, meal: 'Lemon Herb Chicken & Rice', emoji: '🍗', description: 'Juicy chicken thighs with herb rice and charred lemon.', ingredients: ['chicken thighs', 'rice', 'lemon', 'parsley', 'garlic', 'olive oil'], tags: ['30 min', 'Family favorite'] },
    { day: 2, meal: 'Veggie-Packed Stir-Fry', emoji: '🥢', description: 'Crisp vegetables and tofu in a sesame-ginger sauce.', ingredients: ['tofu', 'broccoli', 'carrot', 'bell pepper', 'soy sauce', 'ginger'], tags: ['Vegan option', '25 min'] },
    { day: 3, meal: 'Classic Spaghetti Bolognese', emoji: '🍝', description: 'Slow-simmered beef ragù over al dente spaghetti.', ingredients: ['ground beef', 'spaghetti', 'tomatoes', 'onion', 'carrot', 'parmesan'], tags: ['Comfort food', 'Batch cook'] },
    { day: 4, meal: 'Salmon & Asparagus Sheet Pan', emoji: '🐟', description: 'Oven-roasted salmon with asparagus and lemon-dill butter.', ingredients: ['salmon', 'asparagus', 'lemon', 'dill', 'butter', 'potatoes'], tags: ['Omega-3', '30 min'] },
    { day: 5, meal: 'Huevos Rancheros', emoji: '🌮', description: 'Fried eggs over corn tortillas with black beans and salsa.', ingredients: ['eggs', 'tortillas', 'black beans', 'salsa', 'avocado', 'cilantro'], tags: ['Breakfast', '20 min'] },
    { day: 6, meal: 'Chickpea & Spinach Curry', emoji: '🍛', description: 'Coconut-spiced chickpeas with wilted spinach and rice.', ingredients: ['chickpeas', 'spinach', 'coconut milk', 'onion', 'garlic', 'turmeric'], tags: ['Vegan', 'High-fiber'] },
    { day: 7, meal: 'Greek Yogurt Berry Bowl', emoji: '🫐', description: 'Creamy yogurt with berries, granola and honey drizzle.', ingredients: ['greek yogurt', 'blueberries', 'granola', 'honey', 'chia seeds', 'mint'], tags: ['No-cook', 'Breakfast'] },
  ],
  missing: SAMPLE_MISSING,
  order: SAMPLE_ORDER,
  pantry: {
    eggs: 12, milk: 1, flour: 1, garlic: 1, 'olive oil': 1, lemon: 1, parsley: 1,
    rice: 1, spinach: 1, tomatoes: 1, broccoli: 1, butter: 1, potatoes: 1,
  },
}

/* ---------- helpers ---------- */
const weekday = (i: number) =>
  new Date(Date.now() + i * 86400000).toLocaleDateString('en-US', { weekday: 'long' })

const reveal = (i = 0) =>
  IS_DEMO
    ? { initial: false }
    : {
        initial: { opacity: 0, y: 22 },
        animate: { opacity: 1, y: 0 },
        transition: { delay: i * 0.06, duration: 0.5, ease: 'easeOut' as const },
      }

const stepText = (
  agentId: string,
  diet: string,
  days: number,
  data: PlanResponse | null,
): string => {
  if (data) {
    switch (agentId) {
      case 'orchestrator':
        return 'Routed to MenuPlanner'
      case 'planner':
        return `${data.plan.length} meals drafted`
      case 'validator':
        return data.validation.passed
          ? data.validation.attempts > 1
            ? `Plan validated after ${data.validation.attempts} attempts`
            : 'Plan validated — no issues'
          : `${data.validation.issues.length} issues remain`
      case 'inventory':
        return data.missing.length
          ? `${data.missing.length} missing ingredients found`
          : 'Pantry fully stocked'
      case 'shopper':
        return data.order.status === 'confirmed'
          ? `Order ${data.order.order_id} confirmed`
          : 'No order needed'
    }
  }
  switch (agentId) {
    case 'orchestrator':
      return `Routing your ${diet} request…`
    case 'planner':
      return `Drafting ${days} ${diet} meals from the recipe DB…`
    case 'validator':
      return `Auditing meals against ${diet} rules…`
    case 'inventory':
      return 'Scanning pantry.json…'
    case 'shopper':
      return 'Calling the grocery API…'
  }
  return ''
}

/* ---------- small cards ---------- */
function OrderCard({ order, pantryCount }: { order: OrderResult; pantryCount?: number }) {
  const confirmed = order.status === 'confirmed'
  return (
    <div className="glass relative overflow-hidden rounded-2xl p-5">
      <div className="animate-pulse-glow absolute -right-10 -top-10 h-32 w-32 rounded-full bg-mint/20 blur-2xl" />
      <div className="relative flex items-start gap-4">
        <motion.div
          initial={IS_DEMO ? false : { scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: 'spring', stiffness: 260, damping: 18, delay: 0.2 }}
          className={`grid h-12 w-12 shrink-0 place-items-center rounded-2xl border ${
            confirmed
              ? 'border-mint/30 bg-mint/15 text-mint'
              : 'border-white/10 bg-white/5 text-white/50'
          }`}
        >
          {confirmed ? <CheckCircle2 className="h-6 w-6" /> : <ShoppingCart className="h-6 w-6" />}
        </motion.div>
        <div className="min-w-0">
          <p className={`font-semibold ${confirmed ? 'text-mint' : 'text-white/80'}`}>
            {confirmed ? 'Order confirmed' : 'No order needed'}
          </p>
          {order.order_id && (
            <p className="mt-0.5 font-mono text-xs text-white/45">{order.order_id}</p>
          )}
          <p className="mt-1.5 text-sm text-white/55">{order.message}</p>
          {confirmed && (
            <>
              <p className="mt-2 text-[11px] text-white/35">
                {order.ingredients.length} items · delivery ETA 1–2 days (mock)
              </p>
              {pantryCount !== undefined && (
                <p className="mt-1.5 flex items-center gap-1.5 text-[11px] text-mint/70">
                  <CheckCircle2 className="h-3 w-3" /> Delivery landed — pantry restocked (
                  {pantryCount} items in stock)
                </p>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}

function MealCard({
  meal,
  missing,
  i,
}: {
  meal: Meal
  missing: Set<string>
  i: number
}) {
  return (
    <motion.div {...reveal(i)} className="glass glass-hover flex flex-col rounded-3xl p-5">
      <div className="flex items-center justify-between">
        <span className="text-[11px] uppercase tracking-[0.2em] text-white/40">
          {weekday(meal.day - 1)}
        </span>
        <span className="rounded-full border border-flame/30 bg-flame/15 px-2 py-0.5 text-[11px] font-semibold text-flame-soft">
          Day {meal.day}
        </span>
      </div>
      <div className="mt-4 flex items-center gap-3">
        <span className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-white/10 text-2xl">
          {meal.emoji}
        </span>
        <h3 className="font-display text-lg font-semibold leading-tight">{meal.meal}</h3>
      </div>
      <p className="mt-3 text-sm text-white/55">{meal.description}</p>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {meal.tags.map((t) => (
          <span
            key={t}
            className="rounded-full border border-white/10 bg-white/5 px-2 py-0.5 text-[11px] text-white/60"
          >
            {t}
          </span>
        ))}
      </div>
      <div className="mt-auto border-t border-white/10 pt-3">
        <p className="mb-1.5 text-[10px] uppercase tracking-widest text-white/35">Ingredients</p>
        <div className="flex flex-wrap gap-1.5">
          {meal.ingredients.map((ing) => (
            <span
              key={ing}
              className={`rounded-md border px-2 py-0.5 text-[11px] ${
                missing.has(ing)
                  ? 'border-rose/30 bg-rose/10 text-rose/90'
                  : 'border-mint/25 bg-mint/10 text-mint/80'
              }`}
              title={missing.has(ing) ? 'to buy' : 'in pantry'}
            >
              {ing}
            </span>
          ))}
        </div>
      </div>
    </motion.div>
  )
}

/* ---------- main section ---------- */
export default function Planner() {
  const [phase, setPhase] = useState<Phase>('idle')
  const [step, setStep] = useState(0)
  const [data, setData] = useState<PlanResponse | null>(null)
  const [error, setError] = useState('')
  const [diet, setDiet] = useState('balanced')
  const [days, setDays] = useState(7)
  const autoRan = useRef(false)

  const generate = useCallback(async () => {
    setPhase('working')
    setStep(0)
    setData(null)
    setError('')
    const started = Date.now()
    try {
      const res = await fetchPlan(diet, days)
      const wait = Math.max(0, STEP_MS * AGENTS.length - (Date.now() - started))
      setTimeout(() => {
        setData(res)
        setPhase('done')
        if (res.order.status === 'confirmed') {
          window.dispatchEvent(new Event('pantry-updated'))
        }
      }, wait)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Something went wrong')
      setPhase('error')
    }
  }, [diet, days])

  /* demo mode: render the finished state instantly (used for screenshots) */
  useEffect(() => {
    if (IS_DEMO && !autoRan.current) {
      autoRan.current = true
      setData(SAMPLE_PLAN)
      setStep(AGENTS.length)
      setPhase('done')
      window.dispatchEvent(new Event('pantry-updated'))
    }
  }, [])

  /* pipeline step timer while working */
  useEffect(() => {
    if (phase !== 'working') return
    const t = setInterval(() => {
      setStep((s) => {
        if (s >= AGENTS.length) {
          clearInterval(t)
          return s
        }
        return s + 1
      })
    }, STEP_MS)
    return () => clearInterval(t)
  }, [phase])

  const busy = phase === 'working'
  const missingSet = new Set(data?.missing ?? [])

  return (
    <section id="plan" className="relative py-24">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <SectionHeading
          kicker="The planner"
          title={
            <>
              Plan a week in <span className="text-shimmer italic">one click</span>
            </>
          }
          sub="Set your diet and the number of days — the agent crew handles the rest."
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
          <div className="grid gap-8 lg:grid-cols-[1.1fr_0.9fr]">
            {/* controls */}
            <div className="space-y-7">
              <div>
                <div className="mb-3 flex items-center justify-between">
                  <label className="text-xs uppercase tracking-[0.25em] text-white/50">
                    Dietary preference
                  </label>
                  <span className="text-xs text-white/40">
                    {DIETS.find((d) => d.id === diet)?.label}
                  </span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {DIETS.map((d) => {
                    const active = diet === d.id
                    return (
                      <button
                        key={d.id}
                        onClick={() => setDiet(d.id)}
                        disabled={busy}
                        className={`rounded-xl px-3.5 py-2 text-sm transition-all duration-200 disabled:opacity-50 ${
                          active
                            ? 'shadow-glow border border-transparent bg-gradient-to-r from-flame to-rose font-semibold text-white'
                            : 'glass glass-hover text-white/65'
                        }`}
                      >
                        <span className="mr-1.5">{d.emoji}</span>
                        {d.label}
                      </button>
                    )
                  })}
                </div>
              </div>

              <div>
                <div className="mb-3 flex items-center justify-between">
                  <label className="text-xs uppercase tracking-[0.25em] text-white/50">
                    Days to plan
                  </label>
                  <span className="glass rounded-full px-3 py-1 text-sm font-semibold text-flame-soft">
                    {days} days
                  </span>
                </div>
                <input
                  type="range"
                  min={1}
                  max={14}
                  value={days}
                  onChange={(e) => setDays(Number(e.target.value))}
                  disabled={busy}
                  className="w-full cursor-pointer"
                />
                <div className="mt-1 flex justify-between text-[11px] text-white/35">
                  <span>1 day</span>
                  <span>14 days</span>
                </div>
              </div>

              <button
                onClick={generate}
                disabled={busy}
                className="group relative w-full overflow-hidden rounded-2xl p-[1.5px] disabled:cursor-not-allowed disabled:opacity-70"
                style={{
                  background: 'linear-gradient(90deg, #ff8a3d, #ff5d8f, #a78bfa, #ff8a3d)',
                  backgroundSize: '300% 100%',
                }}
              >
                <span className="flex items-center justify-center gap-2 rounded-2xl bg-ink/50 px-6 py-4 font-semibold text-white backdrop-blur transition group-hover:bg-ink/25">
                  {busy ? (
                    <>
                      <Loader2 className="h-5 w-5 animate-spin" /> Agents at work…
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-5 w-5" /> Generate my {days}-day plan
                    </>
                  )}
                </span>
              </button>
              <p className="text-center text-[11px] text-white/35">
                Orchestrator → MenuPlanner → InventoryChecker → Shopper
              </p>
            </div>

            {/* right column: pipeline / results */}
            <div>
              {phase === 'idle' && (
                <div className="glass grid h-full min-h-[300px] place-items-center rounded-2xl p-8 text-center">
                  <div>
                    <motion.div
                      animate={{ rotate: [0, -8, 8, 0] }}
                      transition={{ repeat: Infinity, duration: 4, ease: 'easeInOut' }}
                      className="shadow-glow mx-auto mb-4 grid h-16 w-16 place-items-center rounded-2xl border border-white/15 bg-gradient-to-br from-flame/30 to-rose/30 text-3xl"
                    >
                      🍳
                    </motion.div>
                    <p className="font-display text-xl">Ready when you are</p>
                    <p className="mx-auto mt-2 max-w-xs text-sm text-white/45">
                      Pick a diet, choose your days, and let the agent crew draft the week.
                    </p>
                  </div>
                </div>
              )}

              {phase === 'working' && (
                <div className="glass rounded-2xl p-5">
                  <p className="mb-5 flex items-center gap-2 text-xs uppercase tracking-[0.25em] text-white/50">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-flame" />
                    Agent pipeline
                  </p>
                  <div>
                    {AGENTS.map((a, i) => {
                      const isDone = i < step
                      const isActive = i === step
                      return (
                        <div key={a.id} className="relative flex items-center gap-3.5 pb-5 last:pb-0">
                          {i < AGENTS.length - 1 && (
                            <span
                              className={`absolute left-[22px] top-12 h-[calc(100%-2.75rem)] w-px transition-colors duration-500 ${
                                isDone ? '' : 'bg-white/10'
                              }`}
                              style={
                                isDone
                                  ? { background: `linear-gradient(${a.color}, ${AGENTS[i + 1].color})` }
                                  : undefined
                              }
                            />
                          )}
                          <div
                            className={`relative z-10 grid h-11 w-11 shrink-0 place-items-center rounded-xl border text-lg transition-all duration-500 ${
                              isDone || isActive ? 'bg-white/10' : 'border-white/10 bg-white/[0.03] opacity-50'
                            }`}
                            style={
                              isDone || isActive
                                ? {
                                    borderColor: `${a.color}66`,
                                    boxShadow: isActive ? `0 0 24px -4px ${a.color}` : `0 0 14px -6px ${a.color}`,
                                  }
                                : undefined
                            }
                          >
                            {isActive ? (
                              <Loader2 className="h-5 w-5 animate-spin" style={{ color: a.color }} />
                            ) : isDone ? (
                              <CheckCircle2 className="h-5 w-5" style={{ color: a.color }} />
                            ) : (
                              <span>{a.emoji}</span>
                            )}
                          </div>
                          <div className="min-w-0 flex-1">
                            <p className="flex items-center gap-2 text-sm font-semibold">
                              {a.name}
                              {isActive && (
                                <span className="animate-pulse rounded bg-white/10 px-1.5 py-0.5 text-[9px] uppercase tracking-widest text-white/50">
                                  working
                                </span>
                              )}
                            </p>
                            <p className="truncate text-xs text-white/45">
                              {isDone || isActive
                                ? stepText(a.id, diet, days, null)
                                : a.role}
                            </p>
                          </div>
                          {isActive && (
                            <span
                              className="h-1.5 w-1.5 animate-ping rounded-full"
                              style={{ background: a.color }}
                            />
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}

              {phase === 'error' && (
                <div className="glass rounded-2xl border-rose/30 p-6">
                  <p className="font-semibold text-rose">The agents hit a snag</p>
                  <p className="mt-1 text-sm text-white/55">{error}</p>
                  <button
                    onClick={generate}
                    className="mt-4 inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-sm transition hover:bg-white/10"
                  >
                    <RefreshCw className="h-4 w-4" /> Try again
                  </button>
                </div>
              )}

              {phase === 'done' && data && (
                <div className="space-y-4">
                  <div className="glass rounded-2xl p-4">
                    <div className="mb-3 flex items-center justify-between">
                      <p className="text-xs uppercase tracking-[0.25em] text-white/50">
                        Pipeline complete
                      </p>
                      <span
                        className={`max-w-[60%] truncate rounded-full border px-2.5 py-0.5 text-[10px] font-mono ${
                          data.model.startsWith('llama') || data.model.includes('-')
                            ? 'border-grape/30 bg-grape/10 text-grape'
                            : 'border-white/10 bg-white/5 text-white/40'
                        }`}
                        title={data.model}
                      >
                        🤖 {data.model}
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {AGENTS.map((a) => (
                        <span
                          key={a.id}
                          className="flex items-center gap-1.5 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" style={{ color: a.color }} />
                          {a.name}
                        </span>
                      ))}
                    </div>
                    {data.validation.passed ? (
                      <p className="mt-3 flex items-center gap-2 text-xs text-mint/80">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        {data.validation.attempts > 1
                          ? `PlanValidator caught issues and the plan was redrafted (${data.validation.attempts} attempts)`
                          : 'PlanValidator audited the draft — all diet rules satisfied'}
                      </p>
                    ) : (
                      <div className="mt-3 rounded-xl border border-rose/25 bg-rose/10 p-3">
                        <p className="text-xs font-semibold text-rose">
                          ⚠️ {data.validation.issues.length} diet violation
                          {data.validation.issues.length === 1 ? '' : 's'} remain
                        </p>
                        <ul className="mt-1.5 list-disc space-y-0.5 pl-4 text-[11px] text-white/55">
                          {data.validation.issues.slice(0, 3).map((i) => (
                            <li key={i}>{i}</li>
                          ))}
                        </ul>
                        {data.validation.critique && (
                          <p className="mt-2 text-[11px] italic text-white/45">
                            {data.validation.critique}
                          </p>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="glass rounded-2xl p-5">
                    <div className="mb-4 flex items-center justify-between">
                      <p className="flex items-center gap-2 text-xs uppercase tracking-[0.25em] text-white/50">
                        <PackageSearch className="h-4 w-4" /> Pantry check
                      </p>
                      <span
                        className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${
                          data.missing.length
                            ? 'border-rose/30 bg-rose/15 text-rose'
                            : 'border-mint/30 bg-mint/15 text-mint'
                        }`}
                      >
                        {data.missing.length} missing
                      </span>
                    </div>
                    {data.missing.length ? (
                      <ul className="max-h-52 space-y-1.5 overflow-auto pr-1">
                        {data.missing.map((m, i) => (
                          <motion.li key={m} {...reveal(i)} className="flex items-center gap-2.5 text-sm text-white/70">
                            <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-rose shadow-[0_0_8px_rgba(255,93,143,0.8)]" />
                            {m}
                          </motion.li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-sm text-mint/80">Fully stocked — nothing to buy 🎉</p>
                    )}
                  </div>

                  <OrderCard
                    order={data.order}
                    pantryCount={
                      data.pantry ? Object.keys(data.pantry).length : undefined
                    }
                  />
                </div>
              )}
            </div>
          </div>

          {/* meal plan grid */}
          {phase === 'done' && data && (
            <motion.div
              {...(IS_DEMO
                ? { initial: false }
                : { initial: { opacity: 0, y: 30 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.6 } })}
              className="mt-10"
            >
              <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-display text-2xl font-semibold">
                  Your {data.plan.length}-day menu
                </h3>
                <span className="text-xs text-white/40">
                  {data.plan.reduce((n, m) => n + m.ingredients.length, 0)} ingredients ·{' '}
                  {data.missing.length} to shop
                </span>
              </div>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {data.plan.map((meal, i) => (
                  <MealCard key={meal.day} meal={meal} missing={missingSet} i={i} />
                ))}
              </div>
            </motion.div>
          )}
        </motion.div>
      </div>
    </section>
  )
}
