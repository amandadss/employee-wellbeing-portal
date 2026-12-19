import React from "react"

export const disclaimer = "This fictional assessment is not a clinical or diagnostic tool."

export function Pending({ error, retry }: { error: string; retry: () => void }) {
  return error ? (
    <div role="alert">
      {error} <button onClick={retry}>Try again</button>
    </div>
  ) : (
    <p role="status">Loading…</p>
  )
}
