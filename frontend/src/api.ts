export type User = { name: string; org: string; role: "employee" | "hr" }
export type Draft = { id: string; answers: (number | null)[] }
export type Result = Draft & { score: number; submitted_at: string }
export type History = { draft: Draft | null; latest: Result | null }
type Metrics = { eligible: number; respondents: number; participation: number | null }
export type Report = {
  teams: string[]
  summary: Metrics & { average?: number }
  breakdown: (Metrics & { team: string })[]
}

export class RequestError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message)
  }
}

export async function api<T>(path: string, data?: unknown): Promise<T> {
  const response = await fetch(
    "/api/" + path,
    data === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        },
  )
  if (!response.ok) {
    if (response.status === 401 && !["login", "me"].includes(path)) {
      throw new RequestError("Session expired. Sign out and sign in again.", 401)
    }
    const body = await response.json().catch(() => null)
    throw new RequestError(
      typeof body?.detail === "string"
        ? body.detail
        : "Request failed. Check your input and try again.",
      response.status,
    )
  }
  return response.json()
}

export function message(error: unknown) {
  return error instanceof RequestError ? error.message : "Connection failed. Please try again."
}
