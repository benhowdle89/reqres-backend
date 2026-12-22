---
name: reqres
description: Give a web app a real backend with ReqRes - saved data and email sign-in from a single HTML page, with no server and no signup, plus its own link on reqres.page. Use when an app or prototype needs to save data, remember things between visits or devices, let people sign in, show other people's entries (a guestbook, poll, RSVP list, leaderboard, waitlist), or be shared at a link, and the user has no backend of their own. Also when the user says to make an app built in a chat real.
---

# ReqRes backend

ReqRes gives an app hosted JSON storage and email-code sign-in over plain HTTP. A project needs no account: create one in a single call, get keys back, and the user claims it later.

## When to use it

- The user wants an app (often one HTML file) that saves data, works across devices, signs people in, or shows other people's entries.
- They have no backend, or want something working now without setting one up.
- They built an app in a chat that saves to the browser and want it real: on their phone and computer, kept for good, or shared. Keep the app looking the same and move its data to ReqRes.

Use something else when they need SQL, realtime subscriptions, file storage or server-side code.

## Steps

1. **Create a project.** With the ReqRes MCP server, call `create_project`. Without it: `curl -s -X POST https://reqres.in/api/projects/sandbox`. The response has `keys.manage` (`pro_...`), `keys.public` (`pub_...`), `claim_url` and `expires_at`.
2. **Create a collection per kind of data** with the manage key: `POST https://reqres.in/api/collections` with `{"name": "guestbook"}`. Ignore the starter `products` collection; it is sample data.
   - Each person's own data (notes, habits, a reading list): leave visibility as the default, `private`.
   - Everyone reads, each person writes their own (guestbook, poll, RSVP, leaderboard): add `"visibility": "shared"`. To change it later: `PATCH https://reqres.in/api/collections/{slug}` with `{"visibility": "shared"}`.
3. **Write the page.** Put only the public key in it. Sign-in and data, all from the browser:
   - `POST https://reqres.in/api/app-users/login`, header `x-api-key: pub_...`, body `{"email"}`: emails the person a code.
   - `POST https://reqres.in/api/app-users/verify`, body `{"token": "<code>"}`: returns `data.session_token` (valid 30 days; keep it in localStorage) and `data.email`.
   - `GET https://reqres.in/app/me` with `Authorization: Bearer <session_token>`: returns the person's `id`, which matches `app_user_id` on their records.
   - `GET/POST https://reqres.in/app/collections/{slug}/records` and `PATCH/DELETE .../records/{id}` with the Bearer token. Bodies are wrapped: `{"data": {...}}`. PATCH merges fields.
   - Everyone's records in a `shared` collection, signed in or not: `GET https://reqres.in/api/collections/{slug}/records?limit=100` with `x-api-key: pub_...`. Newest first; max 100 per page (`?page=2`).
4. **Run it and share it.** In ChatGPT or Claude, `show_app` with the whole HTML file runs it inside the chat, where its requests work. `publish_app` (or `POST https://reqres.in/api/apps` with the manage key and `{"html", "title"}`) hosts it at `https://<id>.reqres.page/`; pass the `app_id` (or `PUT /api/apps/{id}`) to update the same link. To change an app made in another chat, `list_apps` (or `GET /api/apps`) finds its `app_id`, which is also the first part of its link, and `get_app` (or `GET /api/apps/{id}`, page in `data.html`) returns the current page to edit before you republish it. The page may use only the public key, no password fields, and requests only to `https://reqres.in`; up to 200 KB and 10 apps per project.
5. **Give the user the `claim_url`.** Unclaimed projects are deleted after 72 hours, with their published apps. Claiming is free.

## Rules

- Never put the manage key (`pro_...`) in browser code or show it in a page. It can change everything. The public key is read-only and safe in a page.
- Records written by signed-in people are invisible to the public key unless the collection is `shared`. If entries "disappear" for other visitors, the collection is still private.
- In-chat previews such as a canvas block network requests. "Failed to fetch" there is the preview, not ReqRes (CORS allows every origin). Run the app with `show_app` instead, or publish it with `publish_app`.
- A new project allows 250 requests a day, 3 collections, 100 records, 10 signed-in people and 10 published apps. A `429` or `app_user_limit_reached` means the project hit its plan limit; the owner can claim it and upgrade at app.reqres.in.

## Templates

Working single-file apps to start from (guestbook, poll, rsvp, leaderboard, reading-list, habits, waitlist): https://github.com/benhowdle89/reqres-backend/tree/main/templates. Each has a `CONFIG` block at the top for the public key and collection name.

Docs: https://reqres.in/docs (publishing: https://reqres.in/docs#publish-app). Agent guide: https://reqres.in/llms.txt.
