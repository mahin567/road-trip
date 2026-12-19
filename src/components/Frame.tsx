import type { ReactNode } from "react"

/** A card with the corner brackets used across the page. */
export function Frame({ children, on = false, className = "" }: { children: ReactNode; on?: boolean; className?: string }) {
  return (
    <div className={`fr ${on ? "on" : ""} ${className}`}>
      <span className="c c1" aria-hidden="true" />
      <span className="c c2" aria-hidden="true" />
      <span className="c c3" aria-hidden="true" />
      <span className="c c4" aria-hidden="true" />
      {children}
    </div>
  )
}

export function Pill({ level, children }: { level: number; children: ReactNode }) {
  return (
    <span className={`pill lv${level}`}>{children}</span>
  )
}
