import type { Heatmap, Plan, PlanRequest, Route } from "./types"

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? ""

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(BASE + path, init)
  } catch {
    throw new Error("Could not reach the server. Check that the API is running.")
  }
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(body.error ?? `Request failed (${res.status})`)
  return body as T
}

export function fetchPlan(req: PlanRequest): Promise<Plan> {
  return request<Plan>("/api/plan/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  })
}

export function boundsOf(routes: Route[]): { south: number; west: number; north: number; east: number } {
  const pts = routes.flatMap((r) => r.geometry)
  const lats = pts.map((p) => p[0])
  const lons = pts.map((p) => p[1])
  return { south: Math.min(...lats), west: Math.min(...lons), north: Math.max(...lats), east: Math.max(...lons) }
}

export function fetchHeatmap(routes: Route[], loadLbs: number): Promise<Heatmap> {
  const b = boundsOf(routes)
  const q = new URLSearchParams({
    south: String(b.south),
    west: String(b.west),
    north: String(b.north),
    east: String(b.east),
    load_lbs: String(loadLbs),
  })
  return request<Heatmap>("/api/heatmap/?" + q.toString())
}
