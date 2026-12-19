import type { Route } from "../types"
import { LEVELS, formatTime } from "../levels"
import { Frame } from "./Frame"

export function CheckpointTable({ route }: { route: Route }) {
  return (
    <Frame className="side-col">
      <div className="card">
        <div>
          <h3>Checkpoints on {route.label}</h3>
          <p>
            Leaves {formatTime(route.checkpoints[0].eta)}, arrives {formatTime(route.arrival)}. {route.checkpoints.length} checkpoints.
          </p>
        </div>
        <div className="tbox scroll">
          <table className="t" style={{ minWidth: 380 }}>
            <thead>
              <tr>
                <th scope="col" style={{ width: "13%" }}>Mile</th>
                <th scope="col" style={{ width: "23%" }}>ETA</th>
                <th scope="col" style={{ width: "14%" }}>Wind</th>
                <th scope="col" style={{ width: "14%" }}>Rain</th>
                <th scope="col" style={{ width: "12%" }}>Snow</th>
                <th scope="col" style={{ width: "24%" }}>Risk</th>
              </tr>
            </thead>
            <tbody>
              {route.checkpoints.map((c) => {
                const hot = (which: "wind" | "rain" | "snow") => (c.risk.driver === which ? { color: LEVELS[c.risk.level].color, fontWeight: 600 } : undefined)
                return (
                  <tr key={c.mile}>
                    <td className="m">{Math.round(c.mile)}</td>
                    <td className="m">{formatTime(c.eta)}</td>
                    <td className="m" style={hot("wind")}>{Math.round(c.weather.wind_mph)}</td>
                    <td className="m" style={hot("rain")}>{c.weather.rain_in_hr.toFixed(2)}</td>
                    <td className="m" style={hot("snow")}>{c.weather.snow_in_hr.toFixed(1)}</td>
                    <td>
                      <span className={`pill lv${c.risk.level}`}>{c.risk.name}</span>
                      {c.risk.load_override && <span className="mono" title="Raised because of the heavy load"> load</span>}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        <p>Wind in mph, rain and snow in inches per hour. A coloured value is the one setting the risk.</p>
      </div>
    </Frame>
  )
}
