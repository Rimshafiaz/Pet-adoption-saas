# Frontend

Next.js 16 (App Router), React 19, TypeScript and Tailwind CSS 4. Next.js 16 differs from older versions (for example `proxy.ts` replaces `middleware.ts`); check the bundled docs in `node_modules/next/dist/docs/` before changing framework code.

## Setup

Requires Node.js 22.15 or later.

```bash
cd frontend
npm install
cp .env.example .env.local   # then fill in the values
```

`.env.local` needs:

| Variable | Purpose |
|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase anon (publishable) key; never use the service role key |
| `NEXT_PUBLIC_API_URL` | FastAPI base URL, e.g. `http://localhost:8000` |

The backend's CORS allowlist (`ALLOWED_ORIGINS`, default `http://localhost:3000`) must include the frontend origin.

## Running

```bash
npm run dev      # development server on http://localhost:3000
npm run build    # production build (downloads the Google fonts at build time)
npm start        # serve the production build
npm run lint
```

## Tests

```bash
npm test
```

`npm test` compiles `lib/`, `components/` and `tests/` with `tsconfig.test.json` into the git-ignored `.test-build/` and runs them with Node's built-in test runner. There are no extra test dependencies. Tests never contact a server: `fetch` is blocked unless a test installs a fake, and the API and Supabase URLs are placeholder `*.invalid` addresses.

`tests/api/types.test.ts` compares the hand-written types in `lib/api/types/` with the API schema snapshot in `tests/fixtures/openapi.json`: field names, optional and nullable fields, nested types, enum values, and request versus response use. When the backend's request or response schemas change, refresh the snapshot and fix any reported mismatch:

```bash
cd backend
uv run python -c "import json; from app.main import app; print(json.dumps(app.openapi(), indent=2, sort_keys=True))" > ../frontend/tests/fixtures/openapi.json
```

## Structure

| Path | Contents |
|---|---|
| `app/(site)/` | Pages with the yellow top bar: home, `/pets`, `/pets/[id]`, `/login`, `/signup`, `/onboarding` and `/me`, plus their loading and error states |
| `app/shelter/` | Shelter area with the sidebar shell (shelter accounts only) |
| `app/not-found.tsx` | 404 page |
| `components/ui/` | Buttons, form fields, chips, status pills, counts, loading, error and empty states |
| `components/layout/` | Site header, mobile menu, shelter sidebar shell |
| `components/pets/` | Pet card and grid, photo with placeholder, filters, pagination, gallery, health section |
| `components/account/` | Account type and profile fields, the account guard, the shelter area |
| `lib/api/` | API client (`request.ts`), query strings, auth-error helpers, response and request types |
| `lib/auth/` | Route rules, safe `?next=` redirects, sign-up outcomes and sign-out |
| `lib/account/` | Account provider (`GET /me`), guard decisions, onboarding form and request |
| `lib/pets/` | Browse filters held in the URL, labels and dates, overdue rules, public pet requests |
| `lib/images/` | `next/image` loader that asks Cloudinary for resized images |
| `lib/supabase/` | Supabase browser, server and proxy clients |
| `proxy.ts` | Refreshes the Supabase session and sends signed-out visitors from protected pages to `/login` |

## Accounts and roles

- **Sign-up** (`/signup`) creates the Supabase account and then the profile (`POST /onboarding`) in one form. If the profile request fails, the user is already signed in; retrying only repeats the profile request.
- **Email confirmation:** when Supabase returns no session (confirmation turned on), the page asks the user to confirm their email and log in. Profile details are not stored in the meantime, so the user fills them in on `/onboarding` after logging in.
- **Roles** come only from `GET /me` (our `users` table), never from Supabase user metadata. Signed-in pages load `/me` in the browser and redirect: no profile → `/onboarding`; adopter on `/shelter` → `/me`; shelter's home is `/shelter`.
- `proxy.ts` sends signed-out visitors from `/me`, `/onboarding` and `/shelter` to `/login`, and signed-in visitors away from `/login` and `/signup`.

Route guards in `proxy.ts` and the layouts are for user experience only; the FastAPI backend enforces all permissions.

## Browsing pets

- `/pets` and `/pets/[id]` are public and rendered on the server; they call the API without a token and are never cached, so status changes show straight away.
- Filters live in the URL (`species`, `size`, `sex`, `age`, `status`, `page`), so results can be shared and the back button works. Unknown values are ignored rather than sent to the API. Choosing an age hides pets whose age isn't known.
- The longest-listed pet on the current page is shown once as the "Featured pet" (pages with at least three pets).
- Photos use `next/image` with a custom loader: Cloudinary URLs get a width-limited, auto-format transformation, so resizing happens at Cloudinary rather than on the Next.js server.
- "Listed … days ago" and overdue markers use UTC calendar dates.
