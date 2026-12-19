import type { Plan } from "../types"
import { formatDuration, formatMiles } from "../levels"
import { Frame } from "./Frame"

export function ComparisonTable({ plan }: { plan: Plan }) {
  return (
    <Frame>
      <div className="card">
        <div>
          <h3>Why {plan.recommendation.route_id} is recommended</h3>
          {plan.recommendation.reasons.map((r) => (
            <p key={r}>{r}</p>
          ))}
        </div>
        <div className="tbox">
          <table className="t" style={{ minWidth: 640 }}>
            <thead>
              <tr>
                <th scope="col" style={{ width: "20%" }}>Route</th>
                <th scope="col" style={{ width: "13%" }}>Distance</th>
                <th scope="col" style={{ width: "13%" }}>Time</th>
                <th scope="col" style={{ width: "15%" }}>1 · Severe+ mi</th>
                <th scope="col" style={{ width: "13%" }}>2 · High mi</th>
                <th scope="col" style={{ width: "13%" }}>3 · Avg risk</th>
                <th scope="col" style={{ width: "13%" }}>Result</th>
              </tr>
            </thead>
            <tbody>
              {plan.routes.map((r) => (
                <tr key={r.id}>
                  <th scope="row">{r.label}</th>
                  <td className="m">{formatMiles(r.distance_mi)} mi</td>
                  <td className="m">{formatDuration(r.duration_s)}</td>
                  <td className="m">{formatMiles(r.summary.severe_miles)}</td>
                  <td className="m">{formatMiles(r.summary.high_miles)}</td>
                  <td className="m">{r.summary.avg_risk.toFixed(2)}</td>
                  <td>
                    <span className={`pill ${r.recommended ? "rec" : "plain"}`}>{r.recommended ? "Recommended" : `Rank ${r.rank}`}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>Routes are compared in column order. Travel time only breaks a tie.</p>
      </div>
    </Frame>
  )
}
