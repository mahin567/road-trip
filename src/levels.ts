import type { LevelIndex } from "./types"

export const LEVELS: { name: string; color: string; fill: number }[] = [
  { name: "Low", color: "#4cc9a0", fill: 0 },
  { name: "Moderate", color: "#e8c547", fill: 0.16 },
  { name: "High", color: "#f0913a", fill: 0.26 },
  { name: "Severe", color: "#ec5b5b", fill: 0.36 },
  { name: "No Travel", color: "#c58cff", fill: 0.48 },
]

export const levelColor = (l: LevelIndex) => LEVELS[l].color

const dayTime = new Intl.DateTimeFormat(undefined, { weekday: "short", hour: "2-digit", minute: "2-digit", hour12: false })

export function formatTime(iso: string): string {
  return dayTime.format(new Date(iso))
}

export function formatDuration(seconds: number): string {
  const total = Math.round(seconds / 60)
  return `${Math.floor(total / 60)}h ${String(total % 60).padStart(2, "0")}m`
}

export const formatMiles = (n: number) => Math.round(n).toLocaleString("en-US")
