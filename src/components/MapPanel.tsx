import { useEffect, useMemo } from "react"
import { CircleMarker, MapContainer, Polyline, Rectangle, TileLayer, Tooltip, useMap } from "react-leaflet"
import type { LatLngBoundsExpression } from "leaflet"
import type { Heatmap, LevelIndex, Plan, Route } from "../types"
import { LEVELS, formatTime } from "../levels"
import { Frame, Pill } from "./Frame"

function FitRoutes({ routes }: { routes: Route[] }) {
  const map = useMap()
  useEffect(() => {
    const pts = routes.flatMap((r) => r.geometry)
    if (pts.length) map.fitBounds(pts as LatLngBoundsExpression, { padding: [24, 24] })
  }, [routes, map])
  return null
}

/** For each checkpoint of a route, the index of the nearest heatmap cell. */
function nearestCells(route: Route, heat: Heatmap | null): number[] {
  if (!heat) return []
  const k = Math.cos((route.checkpoints[0].lat * Math.PI) / 180)
  return route.checkpoints.map((c) => {
    let best = 0
    let bestD = Infinity
    heat.cells.forEach((cell, i) => {
      const d = (cell.lat - c.lat) ** 2 + ((cell.lon - c.lon) * k) ** 2
      if (d < bestD) {
        bestD = d
        best = i
      }
    })
    return best
  })
}

interface Props {
  plan: Plan
  heat: Heatmap | null
  heatLoading: boolean
  selected: Route
  hour: number
  onHour: (h: number) => void
  onSelect: (id: string) => void
}

export function MapPanel({ plan, heat, heatLoading, selected, hour, onHour, onSelect }: Props) {
  const nearest = useMemo(() => nearestCells(selected, heat), [selected, heat])

  // Worst conditions along the selected route at the chosen forecast hour.
  const peak = useMemo(() => {
    const out = { wind: 0, rain: 0, snow: 0, level: 0 as LevelIndex }
    if (!heat) return out
    for (const i of new Set(nearest)) {
      const cell = heat.cells[i]
      out.wind = Math.max(out.wind, cell.wind[hour])
      out.rain = Math.max(out.rain, cell.rain[hour])
      out.snow = Math.max(out.snow, cell.snow[hour])
      out.level = Math.max(out.level, cell.risk[hour]) as LevelIndex
    }
    return out
  }, [heat, nearest, hour])

  const radius = plan.interval_mi <= 10 ? 3 : plan.interval_mi <= 25 ? 4.5 : 6

  return (
    <Frame className="map-col">
      <div className="card">
        <div className="between">
          <div>
            <h3>{selected.label} on the weather map</h3>
            <p>Dots show risk when the truck arrives. The shading shows the forecast at the hour you pick.</p>
          </div>
        </div>

        <div className="map-wrap">
          <MapContainer center={[39, -98]} zoom={5} className="map" scrollWheelZoom>
            <TileLayer
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
              subdomains="abcd"
              maxZoom={19}
            />
            <FitRoutes routes={plan.routes} />

            {heat?.cells.map((cell) => {
              const lv = cell.risk[hour]
              if (lv === 0) return null
              const { dlat, dlon } = heat.cell
              return (
                <Rectangle
                  key={`${cell.lat},${cell.lon}`}
                  bounds={[
                    [cell.lat - dlat / 2, cell.lon - dlon / 2],
                    [cell.lat + dlat / 2, cell.lon + dlon / 2],
                  ]}
                  pathOptions={{ stroke: false, fillColor: LEVELS[lv].color, fillOpacity: LEVELS[lv].fill }}
                  interactive={false}
                />
              )
            })}

            {plan.routes
              .filter((r) => r.id !== selected.id)
              .map((r) => (
                <Polyline key={r.id} positions={r.geometry} pathOptions={{ color: "#8d8d8d", weight: 3, dashArray: "6 6", opacity: 0.9 }} eventHandlers={{ click: () => onSelect(r.id) }}>
                  <Tooltip sticky>{r.label}</Tooltip>
                </Polyline>
              ))}
            <Polyline positions={selected.geometry} pathOptions={{ color: "#eeeeee", weight: 4 }} />

            {selected.checkpoints.map((c) => (
              <CircleMarker
                key={c.mile}
                center={[c.lat, c.lon]}
                radius={radius}
                pathOptions={{ color: "#121212", weight: 1.5, fillColor: LEVELS[c.risk.level].color, fillOpacity: 1 }}
              >
                <Tooltip>
                  <strong>Mile {Math.round(c.mile)}</strong> · {formatTime(c.eta)}
                  <br />
                  {Math.round(c.weather.wind_mph)} mph wind · {c.weather.rain_in_hr.toFixed(2)} in/hr rain · {c.weather.snow_in_hr.toFixed(1)} in/hr snow
                  <br />
                  {c.risk.name}
                </Tooltip>
              </CircleMarker>
            ))}

            <CircleMarker center={[plan.origin.lat, plan.origin.lon]} radius={8} pathOptions={{ color: "#121212", weight: 2, fillColor: "#eeeeee", fillOpacity: 1 }}>
              <Tooltip>Start: {plan.origin.label}</Tooltip>
            </CircleMarker>
            <CircleMarker center={[plan.destination.lat, plan.destination.lon]} radius={8} pathOptions={{ color: "#121212", weight: 2, fillColor: "#eeeeee", fillOpacity: 1 }}>
              <Tooltip>End: {plan.destination.label}</Tooltip>
            </CircleMarker>
          </MapContainer>
          {heatLoading && <div className="map-note">Loading forecast grid…</div>}
        </div>

        <div>
          <div className="between">
            <label className="mono" htmlFor="hour">
              Forecast hour
            </label>
            <span className="readout">{heat ? `${formatTime(heat.hours[hour])}  (+${hour}h)` : `+${hour}h`}</span>
          </div>
          <input id="hour" type="range" min={0} max={48} step={1} value={hour} disabled={!heat} onChange={(e) => onHour(Number(e.target.value))} aria-label="Forecast hour, 0 to 48 hours from now" />
          <div className="mono between">
            <span>Now</span>
            <span>+12h</span>
            <span>+24h</span>
            <span>+36h</span>
            <span>+48h</span>
          </div>
        </div>

        <div className="stats">
          <div className="stat">
            <span className="mono">Peak wind on route</span>
            <b>{Math.round(peak.wind)} mph</b>
          </div>
          <div className="stat">
            <span className="mono">Peak rain</span>
            <b>{peak.rain.toFixed(2)} in/hr</b>
          </div>
          <div className="stat">
            <span className="mono">Peak snow</span>
            <b>{peak.snow.toFixed(1)} in/hr</b>
          </div>
          <div className="stat">
            <span className="mono">Worst level</span>
            <Pill level={peak.level}>{LEVELS[peak.level].name}</Pill>
          </div>
        </div>

        <div className="leg">
          {LEVELS.map((l, i) => (
            <Pill key={l.name} level={i}>
              {l.name}
            </Pill>
          ))}
        </div>
      </div>
    </Frame>
  )
}
