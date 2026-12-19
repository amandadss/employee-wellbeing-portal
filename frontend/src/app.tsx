import React, { useEffect, useState } from "react"
import { createRoot } from "react-dom/client"
import "@fontsource-variable/inter/index.css"
import "./style.css"
import { api, message, RequestError, User, History } from "./api"
import { Pending } from "./shared"
import { Dashboard } from "./Dashboard"
import { CheckIn, Results } from "./Employee"

function Login({ signedIn }: { signedIn: (user: User) => void }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")
  async function login(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    setBusy(true)
    setError("")
    try {
      signedIn(await api<User>("login", Object.fromEntries(fields)))
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <main className="center">
      <form className="card login" onSubmit={login}>
        <h1>Employee Wellbeing</h1>
        <strong>Your wellbeing matters.</strong>
        <h2>Welcome back!</h2>
        <p>Sign in to access your account</p>
        <label>
          E-mail address
          <input
            type="email"
            name="email"
            autoComplete="username"
            placeholder="name@company.com"
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            name="password"
            autoComplete="current-password"
            placeholder="Enter your password"
            required
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <button disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        <small>Secure access to your organization's wellbeing portal.</small>
      </form>
    </main>
  )
}

function Workspace({ user, exit }: { user: User; exit: () => void }) {
  const hr = user.role === "hr"
  const [history, setHistory] = useState<History>()
  const [results, setResults] = useState(false)
  const [fresh, setFresh] = useState(false)
  function navigate(showResults: boolean) {
    setFresh(false)
    setResults(showResults)
  }
  const [error, setError] = useState("")
  const [logoutError, setLogoutError] = useState("")
  async function load() {
    setError("")
    try {
      const h = await api<History>("checkins")
      setHistory(h)
      navigate(false)
    } catch (e) {
      setError(message(e))
    }
  }
  useEffect(() => {
    if (!hr) void load()
  }, [])
  async function logout() {
    try {
      await api("logout", {})
      exit()
    } catch (e) {
      setLogoutError(message(e))
    }
  }
  return (
    <div className="layout">
      <nav>
        <h2>Wellbeing</h2>
        <p>{hr && "HR "}WORKSPACE</p>
        {hr ? (
          <span className="active">Dashboard</span>
        ) : (
          <>
            <button
              className={!results ? "active" : ""}
              aria-current={!results ? "page" : undefined}
              onClick={() => navigate(false)}
            >
              Check-in
            </button>
            <button
              aria-current={results ? "page" : undefined}
              className={results ? "active" : ""}
              onClick={() => navigate(true)}
            >
              My results
            </button>
          </>
        )}
        <div className="account">
          <strong>{user.name}</strong>
          <p>{hr ? "HR Manager" : "Employee"}</p>
          <button onClick={logout}>Sign out</button>
          {logoutError && <p role="alert">{logoutError}</p>}
        </div>
      </nav>
      <main>
        <h1>{hr ? "HR Dashboard" : results ? "My results" : "Welcome, " + user.name + "!"}</h1>
        <p>
          {hr
            ? "Monitor your organization’s wellbeing and participation"
            : results
              ? "View your latest wellbeing check-in."
              : "Take a moment to check in with yourself."}
        </p>
        {hr ? (
          <Dashboard org={user.org} />
        ) : !history ? (
          <Pending error={error} retry={load} />
        ) : (
          <>
            <div hidden={results}>
              <CheckIn
                key={history.latest?.id ?? "first"}
                draft={history.draft && { id: history.draft.id, answers: history.draft.answers }}
                submitted={(h) => {
                  setHistory(h)
                  setFresh(true)
                  setResults(true)
                }}
              />
            </div>
            {results && history.latest && (
              <Results result={history.latest} fresh={fresh} start={() => navigate(false)} />
            )}
            {results && !history.latest && (
              <section className="card result">
                <h2>No submitted check-ins yet</h2>
                <p>Complete your check-in to see your score here.</p>
                <button onClick={() => navigate(false)}>Go to check-in</button>
              </section>
            )}
          </>
        )}
      </main>
    </div>
  )
}

function App() {
  const [user, setUser] = useState<User | null>()
  const [error, setError] = useState("")
  async function restore() {
    setError("")
    try {
      setUser(await api<User>("me"))
    } catch (e) {
      if (e instanceof RequestError && e.status === 401) setUser(null)
      else setError(message(e))
    }
  }
  useEffect(() => {
    void restore()
  }, [])
  if (user === undefined) return <Pending error={error} retry={restore} />
  return user ? <Workspace user={user} exit={() => setUser(null)} /> : <Login signedIn={setUser} />
}

createRoot(document.getElementById("root")!).render(<App />)
