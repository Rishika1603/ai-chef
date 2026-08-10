export const IS_DEMO = new URLSearchParams(window.location.search).has('demo')

export interface AgentDef {
  id: string
  name: string
  emoji: string
  color: string
  role: string
  tags: string[]
}

export const AGENTS: AgentDef[] = [
  {
    id: 'orchestrator',
    name: 'Orchestrator',
    emoji: '🧭',
    color: '#a78bfa',
    role: 'Routes each request to the right specialist agent — no question gets lost in the kitchen.',
    tags: ['intent routing', 'dispatch'],
  },
  {
    id: 'planner',
    name: 'MenuPlanner',
    emoji: '🍽️',
    color: '#ff8a3d',
    role: 'Builds a full week of meals from the recipe DB, honoring your dietary constraints.',
    tags: ['recipe DB', 'diet rules'],
  },
  {
    id: 'validator',
    name: 'PlanValidator',
    emoji: '🔎',
    color: '#fbbf24',
    role: 'Audits every draft against the diet rules — and sends it back for a re-plan when something slips.',
    tags: ['diet audit', 'feedback loop'],
  },
  {
    id: 'inventory',
    name: 'InventoryChecker',
    emoji: '📦',
    color: '#22d3ee',
    role: 'Compares every required ingredient against your pantry snapshot and finds the gaps.',
    tags: ['pantry scan', 'gap analysis'],
  },
  {
    id: 'shopper',
    name: 'Shopper',
    emoji: '🛒',
    color: '#4ade80',
    role: 'Places a grocery order for the missing items through the grocery API.',
    tags: ['grocery API', 'order confirm'],
  },
]

export const DIETS = [
  { id: 'balanced', label: 'Balanced', emoji: '⚖️' },
  { id: 'vegan', label: 'Vegan', emoji: '🌱' },
  { id: 'keto', label: 'Keto', emoji: '🥩' },
  { id: 'high-protein', label: 'High Protein', emoji: '💪' },
  { id: 'mediterranean', label: 'Mediterranean', emoji: '🫒' },
  { id: 'gluten-free', label: 'Gluten Free', emoji: '🌾' },
] as const
