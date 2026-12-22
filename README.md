# ReqRes: a backend for apps built with AI

[![ReqRes MCP connector](https://glama.ai/mcp/connectors/in.reqres/reqres/badges/score.svg)](https://glama.ai/mcp/connectors/in.reqres/reqres)

Give the app ChatGPT, Claude or your coding agent builds a real backend. Saved data and email sign-in from a single HTML file, with no server to run and no signup to start. Then publish it to its own link on reqres.page and open it on any device.

- **No account to start.** An agent (or you, with one `curl`) creates a project in one call and gets its keys straight back. Claim it within 72 hours to keep it, free.
- **Data that persists.** Collections of JSON records over plain HTTP. Works from any page, any origin, any framework.
- **Real users, from the browser.** People sign in with a code sent to their email, using the project's public key. No server, no password storage, no auth SDK.
- **Private or shared data.** By default each person sees only their own records (a reading list, a habit tracker). Make a collection `shared` and everyone can read every record while each person can still change only their own (a guestbook, a poll, an RSVP list, a leaderboard).
- **Works in the chat and anywhere else.** Connect it to ChatGPT or Claude and ask for an app. It runs right in the chat, and the same file keeps working anywhere you open it.
- **A link to share.** Publish the app to `https://<id>.reqres.page/` in one step. Open it on your phone, add it to your home screen, send it to people. Ask for a change and the same link updates.

```text
You:      Build me a guestbook for my site that actually saves the messages.
ChatGPT:  (creates a ReqRes project, a guestbook collection and the page)
          Here's your guestbook, running below.
You:      Publish it.
ChatGPT:  It's live at https://k3x9p2m7q4ab.reqres.page/
          Claim the project within 72 hours to keep it: https://app.reqres.in/claim/...
```

## Connect your assistant

The ReqRes MCP server is `https://reqres.in/mcp`. It needs no API key or OAuth.

| Where | How |
|---|---|
| ChatGPT | Open chatgpt.com/plugins, choose **Add**, then **Add custom MCP server**. Name it ReqRes, paste `https://reqres.in/mcp`, choose no authentication. Start a message with `@ReqRes`. |
| Claude | Open claude.ai/customize/connectors, choose **Add custom connector**, paste `https://reqres.in/mcp`. The free plan allows one custom connector. |
| Claude Code | `claude mcp add --transport http reqres https://reqres.in/mcp`, or install this repo as a plugin (below). |
| Cursor | Add to `~/.cursor/mcp.json`: `{"mcpServers": {"reqres": {"url": "https://reqres.in/mcp"}}}` |
| VS Code | Add to `.vscode/mcp.json`: `{"servers": {"reqres": {"type": "http", "url": "https://reqres.in/mcp"}}}` |

Tools: `create_project`, `create_collection`, `list_collections`, `create_record`, `list_records`, `get_record`, `update_record`, `patch_record`, `delete_record`, `create_app_user`, `create_app_user_session`, `list_logs`, `show_app` (run an HTML app inside ChatGPT or Claude), `publish_app` (give it a reqres.page link), `list_apps` (find the apps a project published) and `get_app` (read an app's page back to change it).

Then ask for what you want: *"Make me a habit tracker that saves to my account on every device."* *"Build an RSVP page for Saturday's barbecue and give me a link to send."* Already have an app the assistant built? *"Use ReqRes to make this real."*

### Claude Code plugin

This repo is a Claude Code plugin marketplace. It adds the MCP server and a skill that tells Claude when and how to use ReqRes:

```text
/plugin marketplace add benhowdle89/reqres-backend
/plugin install reqres@reqres
```

Or copy [`skills/reqres/SKILL.md`](skills/reqres/SKILL.md) into `~/.claude/skills/reqres/`. For other agents, paste [`snippets/AGENTS.md`](snippets/AGENTS.md) into your project's `AGENTS.md`, `CLAUDE.md` or Cursor rules.

## Templates

Each template is one `index.html` with no build step and no dependencies. Put your project's public key in the `CONFIG` block at the top, open it, and it works.

| Template | What it is | Data |
|---|---|---|
| [guestbook](templates/guestbook) | Anyone reads, signed-in people write | shared |
| [poll](templates/poll) | One vote each, change it any time, live results | shared |
| [rsvp](templates/rsvp) | Event page with going, maybe, can't go, plus guests | shared |
| [leaderboard](templates/leaderboard) | A reaction-time game with a top 10 | shared |
| [reading-list](templates/reading-list) | Your books and their status, on every device | private |
| [habits](templates/habits) | Daily habits with a 7-day grid and streaks | private |
| [waitlist](templates/waitlist) | Join with a verified email, plus an optional note | private |

### Set one up

Ask your assistant: *"Set up the ReqRes guestbook template from github.com/benhowdle89/reqres-backend."* Or do it yourself in a minute:

```bash
# 1. Create a project. No signup. Keep the output: it has your keys and a claim link.
curl -s -X POST https://reqres.in/api/projects/sandbox

# 2. Create the template's collection with the manage key (pro_...).
#    Use "visibility": "shared" for guestbook, poll, rsvp and leaderboard; leave it out for the others.
curl -s -X POST https://reqres.in/api/collections \
  -H "x-api-key: pro_YOUR_MANAGE_KEY" -H "content-type: application/json" \
  -d '{"name": "guestbook", "visibility": "shared"}'

# 3. Put the public key (pub_...) in CONFIG at the top of templates/guestbook/index.html and open it.
```

Then open the claim link from step 1 to keep the project past 72 hours.

## The API in four calls

Everything the templates do is plain HTTP. Bodies for records are wrapped in `{"data": {...}}`.

```bash
# Owner (server side, manage key): create a collection and a record
curl -X POST https://reqres.in/api/collections -H "x-api-key: pro_..." -H "content-type: application/json" -d '{"name": "notes"}'
curl -X POST https://reqres.in/api/collections/notes/records -H "x-api-key: pro_..." -H "content-type: application/json" -d '{"data": {"title": "Hello"}}'

# A person using your app (browser, public key): email a code, then swap it for a session
curl -X POST https://reqres.in/api/app-users/login -H "x-api-key: pub_..." -H "content-type: application/json" -d '{"email": "ada@example.com"}'
curl -X POST https://reqres.in/api/app-users/verify -H "content-type: application/json" -d '{"token": "CODE_FROM_EMAIL"}'

# Their own records, with the session token
curl https://reqres.in/app/collections/notes/records -H "Authorization: Bearer SESSION_TOKEN"
```

| Endpoint | Key | Sees |
|---|---|---|
| `/api/collections/{slug}/records` | manage key `pro_...` (server only) | every record; can change everything |
| `/api/collections/{slug}/records` | public key `pub_...` (safe in a page) | read only: your own records, plus every record in a `shared` collection |
| `/app/collections/{slug}/records` | `Authorization: Bearer <session>` | the person's own records, plus every record in a `shared` collection; changes only their own |

Full reference: [reqres.in/docs](https://reqres.in/docs). For agents: [reqres.in/llms.txt](https://reqres.in/llms.txt).

## Publish it to reqres.page

Any single-file app can have its own link. Over MCP, the assistant calls `publish_app`. From a script or a coding agent, send the whole HTML file with the manage key:

```bash
curl -X POST https://reqres.in/api/apps -H "x-api-key: pro_..." -H "content-type: application/json" \
  -d '{"title": "Guestbook", "html": "<!doctype html>..."}'
# {"data": {"id": "k3x9p2m7q4ab", "url": "https://k3x9p2m7q4ab.reqres.page/", ...}}

# Change it, keep the link
curl -X PUT https://reqres.in/api/apps/k3x9p2m7q4ab -H "x-api-key: pro_..." -H "content-type: application/json" -d '{"html": "<!doctype html>..."}'

# List your apps, or download one to edit by hand
curl https://reqres.in/api/apps -H "x-api-key: pro_..."
curl "https://reqres.in/api/apps/k3x9p2m7q4ab?format=html" -H "x-api-key: pro_..." -o app.html
```

To change an app later from a new chat, give the assistant the project's manage key and the app's link: it finds the app with `list_apps`, reads the page with `get_app`, and republishes it to the same link with `publish_app`. Signed in at [app.reqres.in/apps](https://app.reqres.in/apps), you can also download, replace or delete each app.

The page may use only the public key, has no password fields (sign people in with email codes), and can send requests only to `https://reqres.in`. Up to 200 KB a page and 10 apps per project. Every page gets a small "Made with ReqRes" footer. Apps go with their project, so claim it to keep the link working. Details: [reqres.in/docs#publish-app](https://reqres.in/docs#publish-app).

## Keys and limits

- **Never put the manage key (`pro_...`) in a web page.** It can change everything. The public key (`pub_...`) is read-only and is meant to be in your HTML.
- A new project allows 250 requests a day, 3 collections, 100 records, 10 signed-in people and 10 published apps. A sign-in lasts 30 days on each device. Unclaimed projects are deleted after 72 hours; claiming is free. Paid plans raise the limits: [reqres.in/pricing](https://reqres.in/pricing).
- In-chat previews (a ChatGPT canvas, for example) block network requests, so "Failed to fetch" there is the preview, not ReqRes. Ask the assistant to run it with `show_app`, where requests work, or publish it to reqres.page.

## When to use something else

ReqRes is for getting an app saving data and signing people in within minutes, from one file. If you need SQL, realtime subscriptions, file storage or server-side functions, a full backend such as Supabase or Firebase is a better fit.

## License

MIT. Templates are yours to copy, change and ship.
