import { useCallback, useEffect, useMemo, useState } from "react"
import { fetchHeatmap, fetchPlan } from "./api"
import { CheckpointTable } from "./components/CheckpointTable"
import { ComparisonTable } from "./components/ComparisonTable"
import { MapPanel } from "./components/MapPanel"
import { RouteCards } from "./components/RouteCards"
import { RulesPanel } from "./components/RulesPanel"
import { TripForm, type FormState } from "./components/TripForm"
import type { Heatmap, Plan } from "./types"

/** Tomorrow at 06:00, in the format a datetime-local input wants. */
function defaultDeparture(): string {
  const d = new Date()
  d.setDate(d.getDate() + 1)
  d.setHours(6, 0, 0, 0)
  const pad = (n: number) => String(n).padStart(2, "0")
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

const INITIAL: FormState = { origin: "Dallas, TX", destination: "Denver, CO", departure: defaultDeparture(), loadLbs: 42000, interval: 50 }

export default function App() {
  const [form, setForm] = useState<FormState>(INITIAL)
  const [plan, setPlan] = useState<Plan | null>(null)
  const [heat, setHeat] = useState<Heatmap | null>(null)
  const [loading, setLoading] = useState(false)
  const [heatLoading, setHeatLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedId, setSelectedId] = useState("A")
  const [hour, setHour] = useState(0)

  const analyze = useCallback(async (f: FormState) => {
    setLoading(true)
    setError(null)
    try {
      const result = await fetchPlan({
        origin: f.origin,
        destination: f.destination,
        departure: new Date(f.departure).toISOString(),
        load_lbs: f.loadLbs,
        interval_mi: f.interval,
      })
      setPlan(result)
      setSelectedId(result.recommendation.route_id)
      setHeat(null)
      setHour(0)
      setLoading(false)

      setHeatLoading(true)
      try {
        setHeat(await fetchHeatmap(result.routes, result.load_lbs))
      } catch (e) {
        setError(`Routes are ready, but the weather grid failed: ${(e as Error).message}`)
      } finally {
        setHeatLoading(false)
      }
    } catch (e) {
      setError((e as Error).message)
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void analyze(INITIAL)
  }, [analyze])

  const selected = useMemo(() => plan?.routes.find((r) => r.id === selectedId) ?? plan?.routes[0], [plan, selectedId])

  return (
    <main className="sl">
      <div className="shell">
        <div className="sec">
          <header className="top">
            <div className="brand">
              <span className="node" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="5" cy="18" r="2.2" />
                  <circle cx="19" cy="6" r="2.2" />
                  <path d="M7 17c6-1 3-8 9-10" />
                </svg>
              </span>
              Stormline
            </div>
            <span className="mono">Forecast from Open-Meteo</span>
          </header>

          <div className="head">
            <span className="tag">Trip planner</span>
            <h1 className="h2">
              Pick the route the <span className="dim">weather</span>
              <br />
              will let you finish
            </h1>
            <p className="sub">Each checkpoint is scored against the forecast for the hour the truck reaches it. The three routes are ranked on safety first and time last.</p>
          </div>

          <TripForm value={form} loading={loading} onChange={setForm} onSubmit={() => void analyze(form)} />

          {error && (
            <div className="error" role="alert">
              {error}
            </div>
          )}

          {plan && selected && (
            <>
              <RouteCards routes={plan.routes} selectedId={selected.id} originName={shortName(plan.origin.label)} destinationName={shortName(plan.destination.label)} onSelect={setSelectedId} />
              <ComparisonTable plan={plan} />
              <div className="map-row">
                <MapPanel plan={plan} heat={heat} heatLoading={heatLoading} selected={selected} hour={hour} onHour={setHour} onSelect={setSelectedId} />
                <CheckpointTable route={selected} />
              </div>
              <RulesPanel loadLbs={plan.load_lbs} />
            </>
          )}

          {!plan && !error && <div className="empty">Checking routes and forecast…</div>}
        </div>
      </div>
    </main>
  )
}

const shortName = (label: string) => label.split(",")[0]
