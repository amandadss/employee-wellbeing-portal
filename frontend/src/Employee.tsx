import React, { useState } from "react"
import { api, message, Draft, History, Result } from "./api"
import { disclaimer } from "./shared"

const questions = [
  "How connected do you feel to the people around you?",
  "How supported do you feel at work?",
  "How manageable does your workload feel?",
]

function RatingQuestion({
  index,
  value,
  change,
}: {
  index: number
  value: number | null
  change: (n: number) => void
}) {
  return (
    <fieldset>
      <legend>
        <span>QUESTION {index + 1} OF 3</span>
        {questions[index]}
      </legend>
      <div className="scale">
        {Array.from({ length: 11 }, (_, n) => (
          <label key={n}>
            <input
              type="radio"
              name={"q" + index}
              value={n}
              checked={value === n}
              onChange={() => change(n)}
            />
            <span>{n}</span>
          </label>
        ))}
      </div>
      <div className="ends">
        <span>
          <b>0 — </b>Not at all
        </span>
        <span>
          <b>10 — </b>Extremely
        </span>
      </div>
    </fieldset>
  )
}

export function CheckIn({
  draft,
  submitted,
}: {
  draft: Draft | null
  submitted: (h: History) => void
}) {
  const [entry, setEntry] = useState<Draft>(
    () =>
      draft ?? {
        id: crypto.randomUUID(),
        answers: [null, null, null],
      },
  )
  const [error, setError] = useState("")
  const [notice, setNotice] = useState("")
  const [action, setAction] = useState("")
  const busy = !!action
  async function save(submit: boolean) {
    setNotice("")
    setError("")
    if (submit && entry.answers.includes(null)) {
      setError("Please answer all three questions.")
      document
        .querySelector<HTMLInputElement>('input[name="q' + entry.answers.indexOf(null) + '"]')
        ?.focus()
      return
    }
    setAction(submit ? "Submitting check-in…" : "Saving draft…")
    try {
      const data = await api<History>("checkins", { ...entry, submit })
      if (submit) submitted(data)
      else setNotice("Draft saved.")
    } catch (e) {
      setError(message(e))
    } finally {
      setAction("")
    }
  }
  return (
    <>
      <form
        className="card check"
        onSubmit={(e) => {
          e.preventDefault()
          void save(true)
        }}
      >
        <h2>Wellbeing Check-in</h2>
        <p>Rate each question on a scale from 0 to 10.</p>
        <fieldset disabled={busy} className="questions" aria-label="Check-in questions">
          {questions.map((q, i) => (
            <RatingQuestion
              key={q}
              index={i}
              value={entry.answers[i]}
              change={(n) => {
                setNotice("")
                setError("")
                setEntry({ ...entry, answers: entry.answers.map((v, j) => (j === i ? n : v)) })
              }}
            />
          ))}
        </fieldset>
        {error && <p role="alert">{error}</p>}
        <div className="actions">
          <span role="status">{action || notice}</span>
          <button type="button" className="outline" disabled={busy} onClick={() => save(false)}>
            Save draft
          </button>
          <button disabled={busy}>Submit check-in</button>
        </div>
      </form>
      <footer>HR can only view aggregated wellbeing results.</footer>
    </>
  )
}

export function Results({
  result,
  start,
  fresh,
}: {
  result: Result
  start: () => void
  fresh: boolean
}) {
  return (
    <>
      <section className="card result">
        <div className="tick" aria-hidden="true">
          ✓
        </div>
        {fresh ? (
          <div role="status">
            <h2>Check-in submitted!</h2>
            <p>Your responses have been successfully submitted.</p>
          </div>
        ) : (
          <h2>Latest check-in</h2>
        )}
        <div className="score">
          Your wellbeing score
          <div>
            <strong>{result.score.toFixed(1)}</strong> / 100
          </div>
          <progress aria-label="Wellbeing score" value={result.score} max="100" />
          Based on your three check-in responses
        </div>
        <dl>
          {questions.map((q, i) => (
            <div key={q}>
              <dt>{q}</dt>
              <dd>{result.answers[i]}</dd>
            </div>
          ))}
          <div>
            <dt>Status</dt>
            <dd className="green">Submitted</dd>
          </div>
          <div>
            <dt>Submitted on</dt>
            <dd>
              {new Date(result.submitted_at).toLocaleDateString("en-US", {
                dateStyle: "long",
                timeZone: "UTC",
              })}
            </dd>
          </div>
        </dl>
        <p className="note">Submitted check-ins cannot be edited.</p>
        <button onClick={start}>Start a new check-in</button>
      </section>
      <footer>{disclaimer}</footer>
    </>
  )
}
