export interface Meal {
  day: number
  meal: string
  emoji: string
  description: string
  ingredients: string[]
  tags: string[]
}

export interface OrderResult {
  status: string
  order_id: string | null
  ingredients: string[]
  message: string
}

export interface PlanResponse {
  agent: string
  model: string
  plan: Meal[]
  validation: {
    passed: boolean
    issues: string[]
    attempts: number
    critique: string | null
  }
  missing: string[]
  order: OrderResult
  pantry?: Record<string, number>
}

export type PantryEntry = Record<string, number>

export async function fetchPlan(diet: string, days: number): Promise<PlanResponse> {
  const res = await fetch('/plan', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ diet, days }),
  })
  if (!res.ok) throw new Error(`Plan request failed (${res.status})`)
  return res.json()
}

export async function fetchPantry(): Promise<PantryEntry> {
  const res = await fetch('/pantry')
  if (!res.ok) throw new Error(`Pantry request failed (${res.status})`)
  return res.json()
}

export async function addPantryItem(item: string, qty = 1): Promise<PantryEntry> {
  const res = await fetch('/pantry', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ item, qty }),
  })
  if (!res.ok) throw new Error(`Add item failed (${res.status})`)
  return res.json()
}
