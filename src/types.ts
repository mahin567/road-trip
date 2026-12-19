export type LevelIndex = 0 | 1 | 2 | 3 | 4

export interface Place {
  label: string
  lat: number
  lon: number
}

export interface Risk {
  level: LevelIndex
  name: string
  wind_level: LevelIndex
  rain_level: LevelIndex
  snow_level: LevelIndex
  driver: "wind" | "rain" | "snow" | null
  load_override: boolean
}

export interface Checkpoint {
  mile: number
  weight_mi: number
  lat: number
  lon: number
  eta: string
  weather: { wind_mph: number; rain_in_hr: number; snow_in_hr: number }
  risk: Risk
}

export interface Summary {
  severe_miles: number
  no_travel_miles: number
  high_miles: number
  avg_risk: number
  duration_s: number
  level_miles: number[]
}

export interface Route {
  id: string
  label: string
  distance_mi: number
  duration_s: number
  arrival: string
  geometry: [number, number][]
  checkpoints: Checkpoint[]
  summary: Summary
  rank: number
  recommended: boolean
}

export interface Plan {
  departure: string
  load_lbs: number
  interval_mi: number
  origin: Place
  destination: Place
  routes: Route[]
  recommendation: { route_id: string; reasons: string[] }
}

export interface HeatCell {
  lat: number
  lon: number
  wind: number[]
  rain: number[]
  snow: number[]
  risk: LevelIndex[]
}

export interface Heatmap {
  hours: string[]
  cell: { dlat: number; dlon: number }
  cells: HeatCell[]
}

export interface PlanRequest {
  origin: string
  destination: string
  departure: string
  load_lbs: number
  interval_mi: number
}
