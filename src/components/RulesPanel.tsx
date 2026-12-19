import { LEVELS } from "../levels"
import { Frame, Pill } from "./Frame"

const BANDS = [
  ["< 25", "< 0.10", "< 0.5"],
  ["25 to 34", "0.10 to 0.25", "0.5 to 1.0"],
  ["35 to 44", "0.25 to 0.50", "1.0 to 2.0"],
  ["45 to 54", "0.50 to 1.00", "2.0 to 3.0"],
  ["55 or more", "> 1.00", "> 3.0"],
]

export function RulesPanel({ loadLbs }: { loadLbs: number }) {
  return (
    <div className="two">
      <Frame>
        <div className="card">
          <div>
            <h3>Risk levels</h3>
            <p>A checkpoint takes the worst of wind, rain and snow.</p>
          </div>
          <div className="tbox">
            <table className="t" style={{ minWidth: 460 }}>
              <thead>
                <tr>
                  <th scope="col" style={{ width: "28%" }}>Level</th>
                  <th scope="col" style={{ width: "24%" }}>Wind mph</th>
                  <th scope="col" style={{ width: "24%" }}>Rain in/hr</th>
                  <th scope="col" style={{ width: "24%" }}>Snow in/hr</th>
                </tr>
              </thead>
              <tbody>
                {LEVELS.map((l, i) => (
                  <tr key={l.name}>
                    <th scope="row">
                      <Pill level={i}>{l.name}</Pill>
                    </th>
                    {BANDS[i].map((b) => (
                      <td key={b} className="m">{b}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </Frame>

      <Frame>
        <div className="card">
          <div>
            <h3>Heavy loads raise wind risk</h3>
            <p>Overrides apply before the worst-of rule. Your load is {loadLbs.toLocaleString("en-US")} lb.</p>
          </div>
          <ul className="note">
            <li><b>55 mph or more</b> is No Travel for any load.</li>
            <li><b>45 to 54 mph</b> with a load over 30,000 lb is No Travel.</li>
            <li><b>35 to 44 mph</b> with a load over 40,000 lb is Severe.</li>
          </ul>
          <h3>Choices made where the brief was silent</h3>
          <ul className="note">
            <li>Each checkpoint stands for the miles halfway to its neighbours, so 10, 25 and 50 mile spacing weigh the same.</li>
            <li>Severe miles include No Travel miles. Average risk runs from 1 (Low) to 5 (No Travel), weighted by miles.</li>
            <li>Rain and snow are not added together. The worse one counts. A value on a boundary takes the higher level.</li>
            <li>ETA is the departure time plus the route's driving time, spread evenly over its distance. The forecast hour nearest to the ETA is used.</li>
          </ul>
        </div>
      </Frame>
    </div>
  )
}
