import type { FormEvent } from "react"

export interface FormState {
  origin: string
  destination: string
  departure: string // value of a datetime-local input
  loadLbs: number
  interval: 10 | 25 | 50
}

interface Props {
  value: FormState
  loading: boolean
  onChange: (next: FormState) => void
  onSubmit: () => void
}

export function TripForm({ value, loading, onChange, onSubmit }: Props) {
  const set = <K extends keyof FormState>(key: K, v: FormState[K]) => onChange({ ...value, [key]: v })
  const submit = (e: FormEvent) => {
    e.preventDefault()
    onSubmit()
  }

  return (
    <form className="card" onSubmit={submit}>
      <div className="row">
        <div className="fld">
          <label htmlFor="origin">Origin</label>
          <input id="origin" className="inp" value={value.origin} onChange={(e) => set("origin", e.target.value)} placeholder="City or lat,lon" required />
        </div>
        <div className="fld">
          <label htmlFor="destination">Destination</label>
          <input id="destination" className="inp" value={value.destination} onChange={(e) => set("destination", e.target.value)} placeholder="City or lat,lon" required />
        </div>
        <div className="fld">
          <label htmlFor="departure">Departure</label>
          <input id="departure" className="inp" type="datetime-local" value={value.departure} onChange={(e) => set("departure", e.target.value)} required />
        </div>
        <div className="fld narrow">
          <label htmlFor="load">Load (lb)</label>
          <input
            id="load"
            className="inp"
            type="number"
            min={0}
            max={80000}
            step={500}
            value={value.loadLbs}
            onChange={(e) => set("loadLbs", Number(e.target.value))}
            required
          />
        </div>
        <div className="fld mid">
          <span className="label">Checkpoint every</span>
          <div className="seg" role="group" aria-label="Checkpoint spacing">
            {([10, 25, 50] as const).map((n) => (
              <button key={n} type="button" className={value.interval === n ? "act" : ""} aria-pressed={value.interval === n} onClick={() => set("interval", n)}>
                {n} mi
              </button>
            ))}
          </div>
        </div>
        <button className="btn" type="submit" disabled={loading}>
          {loading ? "Checking weather…" : "Analyze routes"}
        </button>
      </div>
    </form>
  )
}
