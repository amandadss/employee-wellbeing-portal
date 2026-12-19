import React, { useEffect, useRef, useState } from "react"
import { api, message, Report } from "./api"
import { disclaimer, Pending } from "./shared"

function Metric({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <section className="card metric">
      {label}
      <strong className={value.length > 10 ? "small" : ""}>{value}</strong>
      {hint}
    </section>
  )
}

function percentage(value: number | null) {
  return value === null ? "No eligible employees" : value.toFixed(1) + "%"
}

export function Dashboard({ org }: { org: string }) {
  const [team, setTeam] = useState("")
  const [teams, setTeams] = useState<string[]>([])
  const [data, setData] = useState<Report>()
  const [error, setError] = useState("")
  const request = useRef(0)
  async function load(name: string) {
    const id = ++request.current
    setTeam(name)
    setError("")
    setData(undefined)
    try {
      const report = await api<Report>(
        "dashboard" + (name ? "?team=" + encodeURIComponent(name) : ""),
      )
      if (id === request.current) {
        setTeams(report.teams)
        setData(report)
      }
    } catch (e) {
      if (id === request.current) setError(message(e))
    }
  }
  useEffect(() => {
    void load("")
  }, [])
  return (
    <div className="dashboard">
      <header>
        <div>
          <h2>{org}</h2>Reporting period: November 2026
        </div>
        <select aria-label="Team" value={team} disabled={!teams.length}
          onChange={(e) => load(e.target.value)}>
          <option value="">All teams</option>
          {teams.map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
      </header>
      {data ? <ReportBody data={data} team={team} /> : <Pending error={error} retry={() => load(team)} />}
    </div>
  )
}

function ReportBody({ data, team }: { data: Report; team: string }) {
  const { summary: s } = data
  return (
    <>
      <div className="metrics">
        <Metric
          label="Average wellbeing score"
          value={s.average?.toFixed(1) ?? "Insufficient responses"}
          hint={s.average === undefined ? "Minimum 5 respondents required" : "Out of 100"}
        />
        <Metric
          label="Respondents"
          value={String(s.respondents)}
          hint={s.eligible + " eligible employees"}
        />
        <Metric
          label="Participation rate"
          value={percentage(s.participation)}
          hint={team ? "Team participation" : "Organization participation"}
        />
      </div>
      <section className="card teams">
        <h2>Team participation</h2>Submitted check-ins by team
        {!data.breakdown.length && <p>No teams available.</p>}
        {data.breakdown.map((t) => (
          <div key={t.team}>
            <div className="row">
              <strong>{t.team}</strong>
              <span>
                {t.eligible > 0 && t.respondents + "/" + t.eligible + " – "}
                {percentage(t.participation)}
              </span>
            </div>
            {t.participation !== null && (
              <progress aria-label={t.team} value={t.participation} max="100" />
            )}
          </div>
        ))}
      </section>
      <aside>
        <strong>Privacy protected</strong>
        <p>
          Average scores are only displayed for groups with at least 5 respondents. Individual
          responses are never shown.
        </p>
      </aside>
      <footer>{disclaimer}</footer>
    </>
  )
}
