#!/usr/bin/env python3
"""Generate the single-file ReqRes templates from shared parts.

Every template is one standalone index.html with no dependencies, so an
assistant can copy it whole. The shared parts (styles, client, sign-in) are
written once here and inlined into each file.
"""
import json, os, sys, textwrap

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..")

CSS = r"""
:root{color-scheme:light dark;--bg:#fff;--fg:#16171a;--muted:#6e717a;--faint:#9a9da5;--line:#e7e8eb;--panel:#f8f8f9;--accent:#5b5bd6;--accent-fg:#fff;--danger:#d14343;--ok:#2f8f5b;--r:10px}
@media (prefers-color-scheme:dark){:root{--bg:#0e0f11;--fg:#e9eaec;--muted:#959aa3;--faint:#6b7078;--line:#24262b;--panel:#15161a;--accent:#7c7cf0;--danger:#f07171;--ok:#4cc38a}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;-webkit-font-smoothing:antialiased}
main{max-width:600px;margin:0 auto;padding:64px 20px 72px}
h1{font-size:30px;line-height:1.15;letter-spacing:-.022em;font-weight:620;margin:0 0 8px}
h2{font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:36px 0 12px}
p{margin:0}
.lead{color:var(--muted);margin-bottom:28px;max-width:48ch}
.panel{border:1px solid var(--line);background:var(--panel);border-radius:var(--r);padding:16px}
.stack{display:grid;gap:10px}
.row{display:flex;gap:8px;align-items:center}
.between{justify-content:space-between}
label{font-size:13px;font-weight:550;color:var(--muted)}
input,textarea,select{width:100%;min-width:0;font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:9px 11px;outline:none;transition:border-color .15s,box-shadow .15s}
textarea{resize:vertical;min-height:88px}
input:focus,textarea:focus,select:focus{border-color:var(--accent);box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 22%,transparent)}
button{font:inherit;font-size:14px;font-weight:550;white-space:nowrap;border:1px solid transparent;border-radius:8px;padding:9px 14px;background:var(--accent);color:var(--accent-fg);cursor:pointer;transition:filter .15s,background .15s,opacity .15s}
button:hover{filter:brightness(1.06)}
button:active{filter:brightness(.96)}
button:disabled{opacity:.55;cursor:default;filter:none}
button.ghost{background:transparent;color:var(--fg);border-color:var(--line)}
button.ghost:hover{background:var(--panel);filter:none}
button.link{background:none;border:0;padding:0;color:var(--muted);font-weight:500;font-size:13px}
button.link:hover{color:var(--fg);filter:none}
button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.muted{color:var(--muted)}.faint{color:var(--faint)}.small{font-size:13px}
.error{color:var(--danger);font-size:13px}
.error:empty{display:none}
.notice{border:1px solid color-mix(in srgb,var(--danger) 35%,var(--line));background:color-mix(in srgb,var(--danger) 7%,var(--bg));border-radius:var(--r);padding:12px 14px;font-size:13px;margin-bottom:16px}
.notice code{font-size:12px;overflow-wrap:anywhere}
.list{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.empty{color:var(--muted);font-size:14px;padding:22px;text-align:center;border:1px dashed var(--line);border-radius:var(--r)}
.foot{margin-top:56px;font-size:12px;color:var(--faint)}
.foot a{color:inherit}
[hidden]{display:none!important}
@media (max-width:480px){main{padding-top:40px}h1{font-size:26px}.row.wrap{flex-wrap:wrap}}
""".strip()

CLIENT = r"""
// ---- ReqRes client: the same in every template --------------------------
const API = 'https://reqres.in'
const SESSION_KEY = 'reqres:' + CONFIG.publicKey + ':session'

function getSession() {
  try {
    const s = JSON.parse(localStorage.getItem(SESSION_KEY) || 'null')
    return s && s.token && new Date(s.expires_at) > new Date() ? s : null
  } catch { return null }
}
function setSession(s) {
  if (s) localStorage.setItem(SESSION_KEY, JSON.stringify(s))
  else localStorage.removeItem(SESSION_KEY)
}

class SignInNeeded extends Error {
  constructor() { super('Please sign in again.') }
}

async function api(path, { method = 'GET', body, asUser = false } = {}) {
  const headers = {}
  if (body !== undefined) headers['content-type'] = 'application/json'
  if (asUser) {
    const s = getSession()
    if (!s) throw new SignInNeeded()
    headers.authorization = 'Bearer ' + s.token
  } else {
    // The public key is read-only, so it is safe in this file.
    headers['x-api-key'] = CONFIG.publicKey
  }
  let res
  try {
    res = await fetch(API + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) })
  } catch {
    throw new Error('Could not reach ReqRes. If this page is open inside a chat preview, download it and open it in your browser.')
  }
  const json = res.status === 204 ? {} : await res.json().catch(() => ({}))
  if (res.status === 401 && asUser) { setSession(null); throw new SignInNeeded() }
  if (!res.ok) {
    // The app owner's plan limits: say so plainly to the person using the app.
    const message = res.status === 429
      ? 'This app is busy right now. Please try again later.'
      : json.error === 'app_user_limit_reached'
        ? "This app isn't taking new sign-ins right now. If you know who runs it, let them know."
        : json.message || json.error || 'Something went wrong (' + res.status + ').'
    const err = new Error(message)
    err.code = json.error
    throw err
  }
  return json
}

const records = (c) => '/collections/' + encodeURIComponent(c) + '/records'

const reqres = {
  // Email a sign-in code. Creates the person on first sign-in.
  sendCode: (email) => api('/api/app-users/login', { method: 'POST', body: { email } }),
  async verify(code) {
    let data
    try {
      ({ data } = await api('/api/app-users/verify', { method: 'POST', body: { token: String(code).trim() } }))
    } catch (err) {
      const friendly = {
        invalid_token: "That code didn't work. Check it, or send a new one.",
        token_expired: 'That code has expired. Send a new one.',
        token_consumed: 'That code was already used. Send a new one.',
      }[err.code]
      throw friendly ? new Error(friendly) : err
    }
    setSession({ token: data.session_token, expires_at: data.expires_at, email: data.email })
    return reqres.me()
  },
  // The signed-in person, with their id (to tell their records apart).
  async me() {
    const s = getSession()
    if (!s) return null
    if (!s.id) {
      const { data } = await api('/app/me', { asUser: true })
      setSession({ ...s, id: data.id })
    }
    return getSession()
  },
  signOut: () => setSession(null),
  // Everyone's records. Needs the collection's visibility to be "shared".
  all: (c = CONFIG.collection) => api('/api' + records(c) + '?limit=100').then((r) => r.data),
  // Only the signed-in person's records.
  mine: (c = CONFIG.collection) => api('/app' + records(c) + '?limit=100', { asUser: true }).then((r) => r.data),
  add: (data, c = CONFIG.collection) => api('/app' + records(c), { method: 'POST', body: { data }, asUser: true }).then((r) => r.data),
  // Merges the fields you send into the record.
  update: (id, data, c = CONFIG.collection) => api('/app' + records(c) + '/' + id, { method: 'PATCH', body: { data }, asUser: true }).then((r) => r.data),
  remove: (id, c = CONFIG.collection) => api('/app' + records(c) + '/' + id, { method: 'DELETE', asUser: true }),
}

// ---- Small helpers ---------------------------------------------------------
function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag)
  for (const [k, v] of Object.entries(props || {})) {
    if (k === 'class') el.className = v
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v)
    else if (v !== false && v != null) el.setAttribute(k, v === true ? '' : v)
  }
  for (const k of kids.flat()) if (k != null && k !== false) el.append(k.nodeType ? k : document.createTextNode(String(k)))
  return el
}
function ago(iso) {
  const s = (Date.now() - new Date(iso).getTime()) / 1000
  if (s < 60) return 'just now'
  if (s < 3600) return Math.floor(s / 60) + 'm ago'
  if (s < 86400) return Math.floor(s / 3600) + 'h ago'
  if (s < 604800) return Math.floor(s / 86400) + 'd ago'
  return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
}
function needsSetup() {
  if (!/^pub_/.test(CONFIG.publicKey) || /REPLACE/.test(CONFIG.publicKey)) {
    document.getElementById('setup').append(h('div', { class: 'notice' },
      'Add your ReqRes public key (pub_...) to CONFIG at the top of this file. The README says how to get one in a minute, with no signup.'))
    return true
  }
  return false
}
// A shared template whose collection is still private saves each entry but
// nobody else can read it. Say so, once, with the fix.
function warnIfNotShared(saved, everyone) {
  if (!saved || everyone.some((r) => r.id === saved.id)) return
  const box = document.getElementById('setup')
  if (box.childElementCount) return
  box.append(h('div', { class: 'notice' },
    'Saved, but other people cannot see it yet: the "' + CONFIG.collection + '" collection is private. Make it shared once, with your manage key: ',
    h('code', {}, 'curl -X PATCH https://reqres.in/api/collections/' + CONFIG.collection + ' -H "x-api-key: pro_..." -H "content-type: application/json" -d \'{"visibility":"shared"}\'')))
}
""".strip()

def auth_html(label, button='Email me a code'):
    return f"""
  <section class="panel" id="auth" aria-live="polite">
    <form id="auth-email" class="stack">
      <label for="auth-email-input">{label}</label>
      <div class="row"><input id="auth-email-input" type="email" placeholder="you@example.com" autocomplete="email" required><button>{button}</button></div>
    </form>
    <form id="auth-code" class="stack" hidden>
      <label for="auth-code-input">Enter the code we sent to <span id="auth-code-email"></span></label>
      <div class="row"><input id="auth-code-input" inputmode="numeric" autocomplete="one-time-code" placeholder="Code" required><button>Sign in</button></div>
      <div><button type="button" class="link" id="auth-back">Use a different email</button></div>
    </form>
    <div id="auth-done" class="row between" hidden>
      <span class="small muted">Signed in as <strong id="auth-who"></strong></span>
      <button type="button" class="link" id="auth-out">Sign out</button>
    </div>
    <p class="error" id="auth-error" role="alert"></p>
  </section>""".rstrip()

AUTH_JS = r"""
// ---- Sign-in with an emailed code: the same in every template -------------
function mountAuth(onChange) {
  const $ = (id) => document.getElementById(id)
  const emailForm = $('auth-email'), codeForm = $('auth-code'), done = $('auth-done'), err = $('auth-error')
  const show = (step) => { emailForm.hidden = step !== 'email'; codeForm.hidden = step !== 'code'; done.hidden = step !== 'done' }
  const busy = (form, on) => form.querySelectorAll('button, input').forEach((el) => { el.disabled = on })
  const render = () => {
    const s = getSession()
    if (s) { $('auth-who').textContent = s.email; show('done') } else show('email')
  }
  emailForm.addEventListener('submit', async (e) => {
    e.preventDefault(); err.textContent = ''
    const email = $('auth-email-input').value.trim()
    busy(emailForm, true)
    try {
      await reqres.sendCode(email)
      $('auth-code-email').textContent = email
      show('code'); $('auth-code-input').focus()
    } catch (x) { err.textContent = x.message } finally { busy(emailForm, false) }
  })
  codeForm.addEventListener('submit', async (e) => {
    e.preventDefault(); err.textContent = ''
    busy(codeForm, true)
    try {
      await reqres.verify($('auth-code-input').value)
      $('auth-code-input').value = ''
      render(); onChange(getSession())
    } catch (x) { err.textContent = x.message } finally { busy(codeForm, false) }
  })
  $('auth-back').addEventListener('click', () => { err.textContent = ''; show('email') })
  $('auth-out').addEventListener('click', () => { reqres.signOut(); render(); onChange(null) })
  render()
  // Older sessions may lack the person's id, and a session can expire.
  if (getSession()) reqres.me().catch(() => {}).finally(() => { render(); onChange(getSession()) })
  else onChange(null)
  return {
    // Call when an action finds the session has expired.
    expired() { err.textContent = 'Your session ended. Please sign in again.'; render(); onChange(null) },
  }
}
""".strip()


def page(name, title, css_extra, body, config, app_js):
    cfg = json.dumps(config, indent=2, ensure_ascii=False)
    # Keep the key line first and commented.
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
{CSS}
{css_extra.strip()}
</style>
</head>
<body>
<main>
{body.strip()}
  <footer class="foot">Data saved with <a href="https://reqres.in/?ref=template-{name}">ReqRes</a></footer>
</main>
<script>
// Setup (see README): put your ReqRes project's PUBLIC key below. It starts
// with pub_, is read-only and is safe in this file. Never put the manage key
// (pro_...) in a web page.
const CONFIG = {cfg}

{CLIENT}

{AUTH_JS}

// ---- This app ----------------------------------------------------------------
{textwrap.dedent(app_js).strip()}
</script>
</body>
</html>
"""

KEY = 'pub_REPLACE_WITH_YOUR_PUBLIC_KEY'
T = {}

# ---------------------------------------------------------------- guestbook
T['guestbook'] = page('guestbook', 'Guestbook', r"""
.entry{padding:14px 16px;border:1px solid var(--line);border-radius:var(--r)}
.entry .meta{display:flex;gap:8px;align-items:baseline;font-size:13px}
.entry .who{font-weight:600}
.entry .msg{margin-top:4px;white-space:pre-wrap;overflow-wrap:anywhere}
""", f"""
  <h1 id="title"></h1>
  <p class="lead" id="lead"></p>
  <div id="setup"></div>
  <div class="stack">
{auth_html('Sign in with your email to write in the guestbook')}
    <form id="compose" class="panel stack" hidden>
      <input id="name" maxlength="60" placeholder="Your name" autocomplete="name" required>
      <textarea id="message" maxlength="500" placeholder="Write something nice" required></textarea>
      <div class="row between"><span class="small faint" id="count">0 / 500</span><button id="post">Sign the guestbook</button></div>
      <p class="error" id="compose-error" role="alert"></p>
    </form>
  </div>
  <h2>Entries <span class="faint" id="total"></span></h2>
  <ul class="list" id="entries"><li class="empty">Loading…</li></ul>
""", {'publicKey': KEY, 'collection': 'guestbook', 'title': 'Guestbook',
      'intro': 'Leave a note. Anyone can read them; sign in with your email to write one.'}, r"""
const $ = (id) => document.getElementById(id)
$('title').textContent = CONFIG.title
$('lead').textContent = CONFIG.intro
document.title = CONFIG.title
let session = null
let entries = []

function render() {
  $('total').textContent = entries.length ? String(entries.length) : ''
  if (!entries.length) return $('entries').replaceChildren(h('li', { class: 'empty' }, 'No entries yet. Be the first.'))
  $('entries').replaceChildren(...entries.map((r) => h('li', { class: 'entry' },
    h('div', { class: 'meta' },
      h('span', { class: 'who' }, r.data.name || 'Someone'),
      h('span', { class: 'faint' }, ago(r.created_at)),
      session && r.app_user_id === session.id
        ? h('button', { class: 'link', style: 'margin-left:auto', onclick: () => removeEntry(r) }, 'Delete') : null),
    h('p', { class: 'msg' }, r.data.message || ''))))
}

async function load() {
  try { entries = await reqres.all(); render() }
  catch (x) { $('entries').replaceChildren(h('li', { class: 'empty' }, x.message)) }
}

async function removeEntry(r) {
  try { await reqres.remove(r.id); entries = entries.filter((e) => e.id !== r.id); render() }
  catch (x) { if (x instanceof SignInNeeded) auth.expired(); else alert(x.message) }
}

$('message').addEventListener('input', () => { $('count').textContent = $('message').value.length + ' / 500' })
$('compose').addEventListener('submit', async (e) => {
  e.preventDefault(); $('compose-error').textContent = ''
  const name = $('name').value.trim(), message = $('message').value.trim()
  if (!name || !message) return
  $('post').disabled = true
  try {
    const saved = await reqres.add({ name, message })
    localStorage.setItem('guestbook:name', name)
    $('message').value = ''; $('count').textContent = '0 / 500'
    entries = await reqres.all()
    warnIfNotShared(saved, entries)
    if (!entries.some((r) => r.id === saved.id)) entries.unshift(saved)
    render()
  } catch (x) {
    if (x instanceof SignInNeeded) auth.expired(); else $('compose-error').textContent = x.message
  } finally { $('post').disabled = false }
})

const auth = mountAuth((s) => {
  session = s
  $('compose').hidden = !s
  if (s && !$('name').value) $('name').value = localStorage.getItem('guestbook:name') || ''
  render()
})
if (!needsSetup()) load()
""")

# --------------------------------------------------------------------- poll
T['poll'] = page('poll', 'Poll', r"""
.opt{position:relative;display:flex;justify-content:space-between;align-items:center;gap:12px;width:100%;text-align:left;padding:12px 14px;border:1px solid var(--line);border-radius:var(--r);background:var(--bg);color:var(--fg);font-weight:500;overflow:hidden}
.opt:hover{filter:none;border-color:color-mix(in srgb,var(--accent) 45%,var(--line))}
.opt:disabled{opacity:1;cursor:default}
.opt:disabled:hover{border-color:var(--line)}
.opt .bar{position:absolute;inset:0 auto 0 0;background:color-mix(in srgb,var(--accent) 13%,transparent);transition:width .4s ease;z-index:0}
.opt.mine{border-color:var(--accent)}
.opt.mine .bar{background:color-mix(in srgb,var(--accent) 22%,transparent)}
.opt > span{position:relative;z-index:1}
.opt .pct{color:var(--muted);font-variant-numeric:tabular-nums;font-size:13px}
""", f"""
  <h1 id="title"></h1>
  <p class="lead" id="lead"></p>
  <div id="setup"></div>
{auth_html('Sign in with your email to vote')}
  <h2>Results</h2>
  <ul class="list" id="options"></ul>
  <p class="small muted" id="summary" style="margin-top:12px"></p>
  <p class="error" id="vote-error" role="alert"></p>
""", {'publicKey': KEY, 'collection': 'votes', 'question': 'Where should we go for the team lunch?',
      'options': ['Tacos', 'Ramen', 'Pizza', 'Salad'],
      'intro': 'One vote each. You can change yours any time.'}, r"""
const $ = (id) => document.getElementById(id)
$('title').textContent = CONFIG.question
$('lead').textContent = CONFIG.intro
document.title = CONFIG.question
let session = null
let votes = []

// Each person's latest vote counts (records come newest first).
function tally() {
  const seen = new Set(), counts = Object.fromEntries(CONFIG.options.map((o) => [o, 0]))
  let total = 0
  for (const v of votes) {
    const who = v.app_user_id || v.id
    if (seen.has(who) || !(v.data.option in counts)) continue
    seen.add(who); counts[v.data.option]++; total++
  }
  return { counts, total }
}
const myVote = () => session && votes.find((v) => v.app_user_id === session.id)

function render() {
  const { counts, total } = tally(), mine = myVote()
  $('options').replaceChildren(...CONFIG.options.map((o) => {
    const pct = total ? Math.round((counts[o] / total) * 100) : 0
    const isMine = mine && mine.data.option === o
    return h('li', {}, h('button', { class: 'opt' + (isMine ? ' mine' : ''), disabled: !session, onclick: () => vote(o), 'aria-pressed': isMine ? 'true' : 'false' },
      h('span', { class: 'bar', style: 'width:' + pct + '%' }),
      h('span', {}, o, isMine ? h('span', { class: 'small muted' }, '  ·  your vote') : null),
      h('span', { class: 'pct' }, counts[o] + ' · ' + pct + '%')))
  }))
  $('summary').textContent = total ? total + (total === 1 ? ' vote' : ' votes') + (session ? '' : '. Sign in to vote.') : 'No votes yet.'
}

async function load() {
  try { votes = await reqres.all(); render() }
  catch (x) { $('vote-error').textContent = x.message }
}

async function vote(option) {
  $('vote-error').textContent = ''
  try {
    const mine = myVote()
    const saved = mine ? await reqres.update(mine.id, { option }) : await reqres.add({ option })
    votes = await reqres.all()
    warnIfNotShared(saved, votes)
    if (!votes.some((v) => v.id === saved.id)) votes = [saved, ...votes.filter((v) => v.app_user_id !== session.id)]
    render()
  } catch (x) {
    if (x instanceof SignInNeeded) auth.expired(); else $('vote-error').textContent = x.message
  }
}

const auth = mountAuth((s) => { session = s; render() })
if (!needsSetup()) load()
""")

# --------------------------------------------------------------------- rsvp
T['rsvp'] = page('rsvp', 'RSVP', r"""
.facts{display:grid;grid-template-columns:auto 1fr;gap:4px 16px;font-size:14px;margin-bottom:28px}
.facts dt{color:var(--muted)}
.facts dd{margin:0}
.seg{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;padding:3px;border:1px solid var(--line);border-radius:9px;background:var(--bg)}
.seg button{background:transparent;color:var(--muted);padding:7px 8px}
.seg button[aria-pressed=true]{background:var(--panel);color:var(--fg);box-shadow:0 0 0 1px var(--line)}
.people{display:flex;flex-wrap:wrap;gap:6px}
.chip{font-size:13px;padding:4px 10px;border:1px solid var(--line);border-radius:999px}
.chip.me{border-color:var(--accent)}
""", f"""
  <h1 id="title"></h1>
  <p class="lead" id="lead"></p>
  <dl class="facts" id="facts"></dl>
  <div id="setup"></div>
  <div class="stack">
{auth_html('Sign in with your email to RSVP')}
    <form id="form" class="panel stack" hidden>
      <input id="name" maxlength="60" placeholder="Your name" autocomplete="name" required>
      <div class="seg" role="group" aria-label="Are you coming?">
        <button type="button" data-status="going">Going</button>
        <button type="button" data-status="maybe">Maybe</button>
        <button type="button" data-status="no">Can't go</button>
      </div>
      <div class="row"><label for="guests" style="flex:1">Bringing anyone?</label>
        <select id="guests" style="width:auto"><option value="0">Just me</option><option value="1">+1</option><option value="2">+2</option><option value="3">+3</option><option value="4">+4</option></select></div>
      <div class="row between"><span class="small muted" id="saved-note"></span><button id="save">Save RSVP</button></div>
      <p class="error" id="form-error" role="alert"></p>
    </form>
  </div>
  <h2>Going <span class="faint" id="going-count"></span></h2>
  <div class="people" id="going"></div>
  <h2>Maybe <span class="faint" id="maybe-count"></span></h2>
  <div class="people" id="maybe"></div>
  <p class="small muted" id="no-line" style="margin-top:24px"></p>
""", {'publicKey': KEY, 'collection': 'rsvps', 'title': 'Summer barbecue',
      'intro': 'Let us know if you can make it.',
      'when': 'Saturday 12 July, from 2pm', 'where': '14 Park Road',
      'details': 'Bring something for the grill. Kids welcome.'}, r"""
const $ = (id) => document.getElementById(id)
$('title').textContent = CONFIG.title
$('lead').textContent = CONFIG.intro
document.title = CONFIG.title
$('facts').append(...[['When', CONFIG.when], ['Where', CONFIG.where], ['Details', CONFIG.details]]
  .filter(([, v]) => v).flatMap(([k, v]) => [h('dt', {}, k), h('dd', {}, v)]))
let session = null
let rsvps = []
let status = 'going'

const latestPerPerson = () => {
  const seen = new Set()
  return rsvps.filter((r) => { const who = r.app_user_id || r.id; if (seen.has(who)) return false; seen.add(who); return true })
}
const mine = () => session && rsvps.find((r) => r.app_user_id === session.id)

function setStatus(s) {
  status = s
  document.querySelectorAll('.seg button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.status === s)))
}
document.querySelectorAll('.seg button').forEach((b) => b.addEventListener('click', () => setStatus(b.dataset.status)))

function render() {
  const people = latestPerPerson()
  const chips = (list) => list.map((r) => h('span', { class: 'chip' + (session && r.app_user_id === session.id ? ' me' : '') },
    (r.data.name || 'Someone') + (Number(r.data.guests) > 0 ? ' +' + Number(r.data.guests) : '')))
  const count = (list) => list.reduce((n, r) => n + 1 + (Number(r.data.guests) || 0), 0)
  const going = people.filter((r) => r.data.status === 'going'), maybe = people.filter((r) => r.data.status === 'maybe')
  const no = people.filter((r) => r.data.status === 'no')
  $('going').replaceChildren(...(going.length ? chips(going) : [h('span', { class: 'small muted' }, 'No one yet.')]))
  $('maybe').replaceChildren(...(maybe.length ? chips(maybe) : [h('span', { class: 'small muted' }, 'No one yet.')]))
  $('going-count').textContent = going.length ? String(count(going)) : ''
  $('maybe-count').textContent = maybe.length ? String(count(maybe)) : ''
  $('no-line').textContent = no.length ? no.length + " can't make it." : ''
  const m = mine()
  $('save').textContent = m ? 'Update RSVP' : 'Save RSVP'
  $('saved-note').textContent = m ? 'Saved ' + ago(m.updated_at || m.created_at) : ''
}

async function load() {
  try { rsvps = await reqres.all(); render(); fillForm() }
  catch (x) { $('no-line').textContent = x.message }
}
function fillForm() {
  const m = mine()
  if (m) { $('name').value = m.data.name || ''; $('guests').value = String(m.data.guests || 0); setStatus(m.data.status || 'going') }
}

$('form').addEventListener('submit', async (e) => {
  e.preventDefault(); $('form-error').textContent = ''
  const data = { name: $('name').value.trim(), status, guests: Number($('guests').value) }
  if (!data.name) return
  $('save').disabled = true
  try {
    const m = mine()
    const saved = m ? await reqres.update(m.id, data) : await reqres.add(data)
    rsvps = await reqres.all()
    warnIfNotShared(saved, rsvps)
    if (!rsvps.some((r) => r.id === saved.id)) rsvps = [saved, ...rsvps]
    render()
  } catch (x) {
    if (x instanceof SignInNeeded) auth.expired(); else $('form-error').textContent = x.message
  } finally { $('save').disabled = false }
})

setStatus('going')
const auth = mountAuth((s) => { session = s; $('form').hidden = !s; render(); fillForm() })
if (!needsSetup()) load()
""")

# -------------------------------------------------------------- leaderboard
T['leaderboard'] = page('leaderboard', 'Reaction time', r"""
.game{display:grid;place-items:center;height:220px;border-radius:var(--r);border:1px solid var(--line);background:var(--panel);font-size:18px;font-weight:600;cursor:pointer;user-select:none;-webkit-user-select:none;text-align:center;padding:20px;transition:background .12s}
.game.wait{background:color-mix(in srgb,var(--danger) 16%,var(--bg));color:var(--danger)}
.game.go{background:var(--ok);color:#fff;border-color:transparent}
.game small{display:block;font-size:13px;font-weight:500;color:var(--muted);margin-top:6px}
.game.go small{color:#fff}
.board li{display:grid;grid-template-columns:28px 1fr auto;gap:10px;align-items:center;padding:10px 14px;border:1px solid var(--line);border-radius:var(--r);font-variant-numeric:tabular-nums}
.board li.me{border-color:var(--accent)}
.board .rank{color:var(--faint);font-size:13px}
.board .ms{font-weight:600}
""", f"""
  <h1 id="title"></h1>
  <p class="lead" id="lead"></p>
  <div id="setup"></div>
  <div class="game" id="game" role="button" tabindex="0">Click to start</div>
  <p class="small muted" id="best" style="margin:10px 0 20px"></p>
  <div class="stack">
{auth_html('Sign in with your email to save your best time')}
    <form id="submit" class="panel row wrap" hidden>
      <input id="name" maxlength="40" placeholder="Name on the board" autocomplete="nickname" required>
      <button id="submit-btn" disabled>Submit best time</button>
    </form>
    <p class="error" id="submit-error" role="alert"></p>
  </div>
  <h2>Leaderboard</h2>
  <ol class="list board" id="board"><li class="empty" style="display:block">Loading…</li></ol>
""", {'publicKey': KEY, 'collection': 'scores', 'title': 'How fast are you?',
      'intro': 'Click when the box turns green. Sign in to put your best time on the board.'}, r"""
const $ = (id) => document.getElementById(id)
$('title').textContent = CONFIG.title
$('lead').textContent = CONFIG.intro
document.title = CONFIG.title
let session = null
let scores = []
let best = null

// ---- the game
const game = $('game')
let state = 'idle', timer = null, startedAt = 0
function setGame(cls, text, sub) {
  game.className = 'game' + (cls ? ' ' + cls : '')
  game.replaceChildren(h('div', {}, text, sub ? h('small', {}, sub) : null))
}
function press() {
  if (state === 'idle' || state === 'done') {
    state = 'wait'; setGame('wait', 'Wait for green…')
    timer = setTimeout(() => { state = 'go'; startedAt = performance.now(); setGame('go', 'Click!') }, 1200 + Math.random() * 2600)
  } else if (state === 'wait') {
    clearTimeout(timer); state = 'done'; setGame('', 'Too soon', 'Click to try again')
  } else if (state === 'go') {
    const ms = Math.round(performance.now() - startedAt)
    state = 'done'; setGame('', ms + ' ms', 'Click to try again')
    if (best === null || ms < best) best = ms
    $('best').textContent = 'Your best this visit: ' + best + ' ms'
    $('submit-btn').disabled = !session
    $('submit-btn').textContent = 'Submit ' + best + ' ms'
  }
}
game.addEventListener('pointerdown', press)
game.addEventListener('keydown', (e) => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); press() } })

// ---- the board: each person's best time, fastest first
function board() {
  const bestBy = new Map()
  for (const s of scores) {
    const who = s.app_user_id || s.id, ms = Number(s.data.ms)
    if (!(ms > 0)) continue
    if (!bestBy.has(who) || ms < Number(bestBy.get(who).data.ms)) bestBy.set(who, s)
  }
  return [...bestBy.values()].sort((a, b) => a.data.ms - b.data.ms).slice(0, 10)
}
function render() {
  const top = board()
  if (!top.length) return $('board').replaceChildren(h('li', { class: 'empty', style: 'display:block' }, 'No times yet. Set the first one.'))
  $('board').replaceChildren(...top.map((s, i) => h('li', { class: session && s.app_user_id === session.id ? 'me' : '' },
    h('span', { class: 'rank' }, i + 1), h('span', {}, s.data.name || 'Someone'), h('span', { class: 'ms' }, s.data.ms + ' ms'))))
}
async function load() {
  try { scores = await reqres.all(); render() }
  catch (x) { $('board').replaceChildren(h('li', { class: 'empty', style: 'display:block' }, x.message)) }
}

$('submit').addEventListener('submit', async (e) => {
  e.preventDefault(); $('submit-error').textContent = ''
  const name = $('name').value.trim()
  if (!name || best === null) return
  $('submit-btn').disabled = true
  try {
    const mine = scores.filter((s) => s.app_user_id === session.id)
    const current = mine.sort((a, b) => a.data.ms - b.data.ms)[0]
    let saved
    if (!current) saved = await reqres.add({ name, ms: best })
    else if (best < Number(current.data.ms)) saved = await reqres.update(current.id, { name, ms: best })
    else { $('submit-error').textContent = 'Your time on the board (' + current.data.ms + ' ms) is already faster.'; return }
    localStorage.setItem('leaderboard:name', name)
    scores = await reqres.all()
    warnIfNotShared(saved, scores)
    if (!scores.some((s) => s.id === saved.id)) scores = [saved, ...scores]
    render()
  } catch (x) {
    if (x instanceof SignInNeeded) auth.expired(); else $('submit-error').textContent = x.message
  } finally { $('submit-btn').disabled = !session || best === null }
})

const auth = mountAuth((s) => {
  session = s
  $('submit').hidden = !s
  $('submit-btn').disabled = !s || best === null
  if (s && !$('name').value) $('name').value = localStorage.getItem('leaderboard:name') || ''
  render()
})
if (!needsSetup()) load()
""")

# ------------------------------------------------------------- reading-list
T['reading-list'] = page('reading-list', 'Reading list', r"""
.tabs{display:flex;gap:4px;flex-wrap:wrap;margin:28px 0 12px}
.tabs button{background:transparent;color:var(--muted);border:1px solid transparent;padding:6px 10px;font-size:13px}
.tabs button[aria-pressed=true]{color:var(--fg);border-color:var(--line);background:var(--panel)}
.book{display:grid;grid-template-columns:1fr auto;gap:4px 12px;align-items:center;padding:12px 14px;border:1px solid var(--line);border-radius:var(--r)}
.book .t{font-weight:600;overflow-wrap:anywhere}
.book .a{color:var(--muted);font-size:13px}
.book select{width:auto;font-size:13px;padding:5px 8px}
.book.done .t{color:var(--muted)}
""", f"""
  <h1 id="title"></h1>
  <p class="lead" id="lead"></p>
  <div id="setup"></div>
  <div class="stack">
{auth_html('Sign in with your email to see your list')}
    <form id="add" class="panel stack" hidden>
      <div class="row wrap"><input id="book-title" maxlength="140" placeholder="Title" required><input id="book-author" maxlength="80" placeholder="Author"></div>
      <div class="row between"><span class="small faint">Saved to your account</span><button id="add-btn">Add book</button></div>
      <p class="error" id="add-error" role="alert"></p>
    </form>
  </div>
  <div id="shelf" hidden>
    <div class="tabs" id="tabs"></div>
    <ul class="list" id="books"></ul>
  </div>
""", {'publicKey': KEY, 'collection': 'books', 'title': 'Reading list',
      'intro': 'Your books, saved to your account. Sign in on any device to pick up where you left off.'}, r"""
const $ = (id) => document.getElementById(id)
$('title').textContent = CONFIG.title
$('lead').textContent = CONFIG.intro
document.title = CONFIG.title
const STATUSES = [['want', 'Want to read'], ['reading', 'Reading'], ['done', 'Finished']]
let session = null
let books = []
let filter = 'all'

function render() {
  const counts = Object.fromEntries(STATUSES.map(([k]) => [k, books.filter((b) => b.data.status === k).length]))
  $('tabs').replaceChildren(...[['all', 'All', books.length], ...STATUSES.map(([k, l]) => [k, l, counts[k]])].map(([k, l, n]) =>
    h('button', { 'aria-pressed': String(filter === k), onclick: () => { filter = k; render() } }, l + ' ', h('span', { class: 'faint' }, n))))
  const shown = filter === 'all' ? books : books.filter((b) => b.data.status === filter)
  if (!shown.length) return $('books').replaceChildren(h('li', { class: 'empty' }, books.length ? 'Nothing here.' : 'Your list is empty. Add a book above.'))
  $('books').replaceChildren(...shown.map((b) => {
    const select = h('select', { 'aria-label': 'Status', onchange: (e) => setStatus(b, e.target.value) },
      ...STATUSES.map(([k, l]) => h('option', { value: k, selected: b.data.status === k }, l)))
    return h('li', { class: 'book' + (b.data.status === 'done' ? ' done' : '') },
      h('div', {}, h('div', { class: 't' }, b.data.title), b.data.author ? h('div', { class: 'a' }, b.data.author) : null),
      h('div', { class: 'row' }, select, h('button', { class: 'link', onclick: () => removeBook(b), 'aria-label': 'Remove ' + b.data.title }, 'Remove')))
  }))
}

function failed(x, where) { if (x instanceof SignInNeeded) auth.expired(); else $(where).textContent = x.message }

async function load() {
  try { books = await reqres.mine(); render() } catch (x) { failed(x, 'add-error') }
}
async function setStatus(b, status) {
  try { const saved = await reqres.update(b.id, { status }); books = books.map((x) => (x.id === b.id ? saved : x)); render() }
  catch (x) { failed(x, 'add-error') }
}
async function removeBook(b) {
  try { await reqres.remove(b.id); books = books.filter((x) => x.id !== b.id); render() }
  catch (x) { failed(x, 'add-error') }
}

$('add').addEventListener('submit', async (e) => {
  e.preventDefault(); $('add-error').textContent = ''
  const title = $('book-title').value.trim(), author = $('book-author').value.trim()
  if (!title) return
  $('add-btn').disabled = true
  try {
    const saved = await reqres.add({ title, author, status: 'want' })
    books = [saved, ...books]
    $('book-title').value = ''; $('book-author').value = ''; $('book-title').focus()
    render()
  } catch (x) { failed(x, 'add-error') } finally { $('add-btn').disabled = false }
})

const auth = mountAuth((s) => {
  session = s
  $('add').hidden = !s; $('shelf').hidden = !s
  books = []
  if (s) load()
})
needsSetup()
""")

# ------------------------------------------------------------------- habits
T['habits'] = page('habits', 'Habits', r"""
.grid{display:grid;gap:8px}
.habit,.days-head{display:grid;grid-template-columns:minmax(0,1fr) repeat(7,34px) 56px;gap:6px;align-items:center}
.days-head{font-size:11px;color:var(--faint);text-align:center}
.days-head span:first-child{text-align:left}
.habit{padding:10px 12px;border:1px solid var(--line);border-radius:var(--r)}
.habit .n{font-weight:600;overflow-wrap:anywhere}
.day{width:34px;height:34px;padding:0;border-radius:8px;background:var(--bg);border:1px solid var(--line)}
.day:hover{filter:none;border-color:color-mix(in srgb,var(--ok) 50%,var(--line))}
.day[aria-pressed=true]{background:var(--ok);border-color:transparent}
.day.today{box-shadow:0 0 0 2px color-mix(in srgb,var(--accent) 35%,transparent)}
.streak{font-size:12px;color:var(--muted);text-align:right;font-variant-numeric:tabular-nums}
@media (max-width:480px){.habit,.days-head{grid-template-columns:minmax(0,1fr) repeat(7,28px) 44px}.day{width:28px;height:28px}}
""", f"""
  <h1 id="title"></h1>
  <p class="lead" id="lead"></p>
  <div id="setup"></div>
  <div class="stack">
{auth_html('Sign in with your email to see your habits')}
    <form id="add" class="panel row" hidden>
      <input id="habit-name" maxlength="60" placeholder="New habit, e.g. Read 20 minutes" required>
      <button id="add-btn">Add</button>
    </form>
    <p class="error" id="error" role="alert"></p>
  </div>
  <div id="tracker" hidden style="margin-top:28px">
    <div class="days-head" id="days-head"></div>
    <div class="grid" id="habits" style="margin-top:8px"></div>
  </div>
""", {'publicKey': KEY, 'collection': 'habits', 'title': 'Habits',
      'intro': 'Tick off each day. Your habits are saved to your account, on every device.'}, r"""
const $ = (id) => document.getElementById(id)
$('title').textContent = CONFIG.title
$('lead').textContent = CONFIG.intro
document.title = CONFIG.title
let session = null
let habits = []

// Local calendar days, oldest first, ending today.
const dayKey = (d) => d.toLocaleDateString('en-CA')
const lastDays = (n) => Array.from({ length: n }, (_, i) => { const d = new Date(); d.setDate(d.getDate() - (n - 1 - i)); return d })
function streak(done) {
  const set = new Set(done), d = new Date()
  if (!set.has(dayKey(d))) d.setDate(d.getDate() - 1)
  let n = 0
  while (set.has(dayKey(d))) { n++; d.setDate(d.getDate() - 1) }
  return n
}

function render() {
  const days = lastDays(7), today = dayKey(new Date())
  $('days-head').replaceChildren(h('span', {}, ''), ...days.map((d) => h('span', {}, d.toLocaleDateString(undefined, { weekday: 'narrow' }) + ' ' + d.getDate())), h('span', {}, ''))
  if (!habits.length) return $('habits').replaceChildren(h('div', { class: 'empty' }, 'No habits yet. Add one above.'))
  $('habits').replaceChildren(...habits.map((hb) => {
    const done = new Set(hb.data.done || []), s = streak(hb.data.done || [])
    return h('div', { class: 'habit' },
      h('div', {}, h('div', { class: 'n' }, hb.data.name), h('button', { class: 'link', onclick: () => removeHabit(hb) }, 'Remove')),
      ...days.map((d) => { const k = dayKey(d); return h('button', { class: 'day' + (k === today ? ' today' : ''), 'aria-pressed': String(done.has(k)), 'aria-label': hb.data.name + ', ' + d.toDateString(), onclick: () => toggle(hb, k) }) }),
      h('span', { class: 'streak' }, s ? s + (s === 1 ? ' day' : ' days') : ''))
  }))
}

function failed(x) { if (x instanceof SignInNeeded) auth.expired(); else $('error').textContent = x.message }

async function load() { try { habits = (await reqres.mine()).reverse(); render() } catch (x) { failed(x) } }
async function toggle(hb, k) {
  $('error').textContent = ''
  const set = new Set(hb.data.done || [])
  set.has(k) ? set.delete(k) : set.add(k)
  // Keep a year of history.
  const done = [...set].sort().slice(-366)
  hb.data = { ...hb.data, done }; render()
  try { await reqres.update(hb.id, { done }) } catch (x) { failed(x); load() }
}
async function removeHabit(hb) {
  if (!confirm('Remove "' + hb.data.name + '" and its history?')) return
  try { await reqres.remove(hb.id); habits = habits.filter((x) => x.id !== hb.id); render() } catch (x) { failed(x) }
}

$('add').addEventListener('submit', async (e) => {
  e.preventDefault(); $('error').textContent = ''
  const name = $('habit-name').value.trim()
  if (!name) return
  $('add-btn').disabled = true
  try { habits = [...habits, await reqres.add({ name, done: [] })]; $('habit-name').value = ''; render() }
  catch (x) { failed(x) } finally { $('add-btn').disabled = false }
})

const auth = mountAuth((s) => {
  session = s
  $('add').hidden = !s; $('tracker').hidden = !s
  habits = []
  if (s) load()
})
needsSetup()
""")

# ----------------------------------------------------------------- waitlist
T['waitlist'] = page('waitlist', 'Waitlist', r"""
.hero{padding-top:24px}
.hero h1{font-size:40px;letter-spacing:-.03em}
.joined{border:1px solid color-mix(in srgb,var(--ok) 40%,var(--line));background:color-mix(in srgb,var(--ok) 8%,var(--bg));border-radius:var(--r);padding:18px}
.joined strong{display:block;font-size:16px;margin-bottom:2px}
""", f"""
  <div class="hero">
    <p class="small muted" id="product" style="margin-bottom:10px;font-weight:600"></p>
    <h1 id="headline"></h1>
    <p class="lead" id="lead"></p>
  </div>
  <div id="setup"></div>
  <div class="stack">
{auth_html('Your email', 'Join the waitlist')}
    <form id="details" class="panel stack" hidden>
      <label for="note" id="question"></label>
      <textarea id="note" maxlength="500"></textarea>
      <div class="row between"><span class="small faint">Last step</span><button id="join">Finish joining</button></div>
      <p class="error" id="error" role="alert"></p>
    </form>
    <div class="joined" id="joined" hidden><strong>You're on the list.</strong><span class="small muted" id="joined-note"></span></div>
  </div>
""", {'publicKey': KEY, 'collection': 'waitlist', 'product': 'Acme', 'headline': 'Something new is coming',
      'intro': "Join the waitlist and we'll email you when it's ready. We'll send a code to confirm your address.",
      'question': 'What would you use it for? (optional)'}, r"""
const $ = (id) => document.getElementById(id)
$('product').textContent = CONFIG.product
$('headline').textContent = CONFIG.headline
$('lead').textContent = CONFIG.intro
$('question').textContent = CONFIG.question
document.title = CONFIG.product + ' waitlist'
let session = null

function showJoined(entry) {
  $('details').hidden = true; $('joined').hidden = false
  $('joined-note').textContent = "We'll be in touch at " + (entry.data.email || session.email) + '.'
}

async function check() {
  try {
    const [entry] = await reqres.mine()
    if (entry) showJoined(entry); else { $('details').hidden = false; $('joined').hidden = true }
  } catch (x) { if (x instanceof SignInNeeded) auth.expired(); else $('error').textContent = x.message }
}

$('details').addEventListener('submit', async (e) => {
  e.preventDefault(); $('error').textContent = ''
  $('join').disabled = true
  try { showJoined(await reqres.add({ email: session.email, note: $('note').value.trim(), joined_at: new Date().toISOString() })) }
  catch (x) { if (x instanceof SignInNeeded) auth.expired(); else $('error').textContent = x.message }
  finally { $('join').disabled = false }
})

const auth = mountAuth((s) => {
  session = s
  $('details').hidden = true; $('joined').hidden = true
  if (s) check()
})
needsSetup()
""")

for name, html in T.items():
    d = os.path.join(OUT, 'templates', name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'index.html'), 'w') as f:
        f.write(html)
    print(name, len(html))
