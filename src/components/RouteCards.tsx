import type { Route } from "../types"
import { LEVELS, formatDuration, formatMiles } from "../levels"
import { Frame } from "./Frame"

/** Risk along the route as a single colour strip, start on the left. */
function stripBackground(route: Route): string {
  const total = route.checkpoints.reduce((sum, c) => sum + c.weight_mi, 0) || 1
  let at = 0
  const stops = route.checkpoints.map((c) => {
    const from = (at / total) * 100
    at += c.weight_mi
    return `${LEVELS[c.risk.level].color} ${from.toFixed(2)}% ${((at / total) * 100).toFixed(2)}%`
  })
  return `linear-gradient(90deg, ${stops.join(", ")})`
}

interface Props {
  routes: Route[]
  selectedId: string
  originName: string
  destinationName: string
  onSelect: (id: string) => void
}

export function RouteCards({ routes, selectedId, originName, destinationName, onSelect }: Props) {
  return (
    <div className="cards">
      {routes.map((r) => (
        <Frame key={r.id} on={r.id === selectedId}>
          <button className="rc" onClick={() => onSelect(r.id)} aria-pressed={r.id === selectedId} aria-label={`Show ${r.label}`}>
            <div className="card">
              <div className="rtop">
                <span className="node mono dark">{r.id}</span>
                <div className="grow">
                  <div className="rname">{r.label}</div>
                  <div className="mono">
                    {formatMiles(r.distance_mi)} mi · {formatDuration(r.duration_s)}
                  </div>
                </div>
                <span className={`pill ${r.recommended ? "rec" : "plain"}`}>{r.recommended ? "Recommended" : `Rank ${r.rank}`}</span>
              </div>
              <div className="strip" style={{ background: stripBackground(r) }} role="img" aria-label="Risk along the route from origin to destination" />
              <div className="mono spread">
                <span>{originName}</span>
                <span>Risk along the route</span>
                <span>{destinationName}</span>
              </div>
              <div className="facts">
                <div>
                  <span className="mono">Severe+ mi</span>
                  <b>{formatMiles(r.summary.severe_miles)}</b>
                </div>
                <div>
                  <span className="mono">High mi</span>
                  <b>{formatMiles(r.summary.high_miles)}</b>
                </div>
                <div>
                  <span className="mono">Avg risk</span>
                  <b>{r.summary.avg_risk.toFixed(2)}</b>
                </div>
              </div>
            </div>
          </button>
        </Frame>
      ))}
    </div>
  )
}
