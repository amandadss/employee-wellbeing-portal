import assert from "node:assert/strict"
import { mkdir } from "node:fs/promises"
import { chromium } from "playwright-core"

// Exercise the running portal without saving or submitting employee answers.
const base = process.env.BASE_URL || "http://127.0.0.1:5173"
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1200, height: 900 } })
page.setDefaultTimeout(8000)
const errors = []
page.on("pageerror", error => errors.push(error.message))
const button = name => page.getByRole("button", { name, exact: true }).click()
const team = page.getByLabel("Team", { exact: true })

// Desktop reference values in docs/design-spec.md. Allow fractional layout.
const cards = {
  login: [380, 170, 440, 560],
  "check-in": [250, 101, 904, 742],
  results: [250, 101, 904, 742],
  dashboard: [257, 194, 241, 120],
  marketing: [257, 194, 241, 120],
}

async function capture(name) {
  await page.evaluate(() => document.fonts.ready)
  assert.ok(await page.evaluate(() =>
    Array.from(document.fonts).some(f => f.family.includes("Inter") && f.status === "loaded")))
  for (const width of [320, 375, 390, 768, 1024, 1200, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      name + " overflows at " + width)
    if (process.env.CAPTURE_DIR && [375, 1200].includes(width)) {
      await mkdir(process.env.CAPTURE_DIR, { recursive: true })
      await page.screenshot({ path: process.env.CAPTURE_DIR + "/" + name + "-" + width + ".png", fullPage: true })
    }
  }
  await page.setViewportSize({ width: 1200, height: 900 })
  const box = await page.locator(".card:visible").first().boundingBox()
  for (const [index, key] of ["x", "y", "width", "height"].entries()) {
    assert.ok(Math.abs(box[key] - cards[name][index]) <= 2, name + " " + key + " = " + box[key])
  }
  if (name === "check-in") {
    const scale = await page.locator(".scale").first().boundingBox()
    assert.equal(scale.width, 670)
    assert.equal(scale.height, 50)
  }
  console.log(name, box)
}

async function login(alias) {
  await page.getByLabel("E-mail address").fill(alias + ".test")
  await page.getByLabel("Password").fill("DemoOnly!26")
  await button("Sign in")
  await page.getByRole("navigation").waitFor()
  assert.ok((await page.context().cookies()).some(c =>
    c.name === "session" && c.httpOnly && c.sameSite === "Strict"))
}

async function logout() {
  await button("Sign out")
  await page.getByLabel("Password").waitFor()
  assert.equal((await page.request.get(base + "/api/me")).status(), 401)
}

async function select(name) {
  const received = page.waitForResponse(r => new URL(r.url()).pathname === "/api/dashboard"
    && new URL(r.url()).searchParams.get("team") === name)
  await team.focus()
  await team.selectOption(name)
  const report = await (await received).json()
  assert.deepEqual(Object.keys(report).sort(), ["breakdown", "summary", "teams"])
  assert.equal(report.breakdown.length, 1)
  assert.equal(report.breakdown[0].team, name)
  assert.deepEqual(Object.keys(report.breakdown[0]).sort(), ["eligible", "participation", "respondents", "team"])
  const s = report.summary
  const keys = ["eligible", "participation", "respondents"]
  if (s.respondents >= 5) keys.unshift("average")
  assert.deepEqual(Object.keys(s).sort(), keys)
  await page.locator(".teams").getByText(name, {exact:true}).waitFor()
  assert.ok(await team.evaluate(element => document.activeElement === element))
  assert.equal(await team.inputValue(), name)
  assert.deepEqual(await page.locator(".metric strong").allTextContents(), [
    s.respondents < 5 ? "Insufficient responses" : s.average.toFixed(1),
    String(s.respondents),
    s.eligible ? s.participation.toFixed(1) + "%" : "No eligible employees",
  ])
  console.log(name, s)
}

try {
  await page.goto(base)
  await page.getByLabel("Password").waitFor()
  await capture("login")
  await login("alex@acme")
  await page.locator(".scale").first().waitFor()
  await page.reload()
  await page.locator(".scale").first().waitFor()
  assert.equal(await page.getByRole("radio").count(), 33)
  for (const [i, value] of [7, 8, 6].entries()) {
    await page.locator('input[name="q' + i + '"][value="' + value + '"]').check()
  }
  await capture("check-in")
  assert.equal((await page.request.get(base + "/api/dashboard")).status(), 403)
  await logout()
  await login("sam@acme")
  await page.locator(".scale").first().waitFor()
  await button("My results")
  await page.getByText("Latest check-in").waitFor()
  assert.equal(await page.locator("dd").count(), 5)
  await capture("results")
  await logout()
  await login("hr@acme")
  await page.locator(".metrics").waitFor()
  await capture("dashboard")
  assert.equal((await page.request.get(base + "/api/checkins")).status(), 403)
  assert.equal((await page.request.get(base + "/api/dashboard?team=Product")).status(), 404)
  await select("Engineering")
  await select("Marketing")
  await capture("marketing")
  await select("Operations")
  await select("Empty Team")
  await logout()
  await login("hr@beta")
  await page.locator(".metrics").waitFor()
  await select("Product")
  await select("Support")
  await logout()
  assert.deepEqual(errors, [])
  console.log("PASS portal review")
} finally {
  await browser.close()
}
