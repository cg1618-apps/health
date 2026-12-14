# Frontend

React + Vite with `art`'s foundation, which is `food`'s: react-router 7,
TanStack Query, Tailwind 4 with `food`'s design tokens, Vitest, oxlint. Why
that and not `media`'s is in
`notes/decisions/2026-12-14-the-frontend-foundation-is-arts.md`. UI text is
Traditional Chinese.

## Layout

| Path | Holds |
| --- | --- |
| `src/routes.jsx` | the route table |
| `src/api/client.js` | **the only file that calls `fetch`**; errors carry `.status` and `.body`, and FastAPI's validation array becomes one sentence |
| `src/api/endpoints.js` | every API URL |
| `src/hooks/useApi.js` | `useApiQuery`; no component builds a query key or a fetch by hand |
| `src/lib/nav.js` | the sections of the app and which one a path belongs to |
| `src/lib/cx.js` | joins class names; a primitive's `className` extends its classes, never replaces them |
| `src/components/layout/Layout.jsx` | the frame: the navigation from `lib/nav.js` and the content column |
| `src/components/ui/primitives.jsx` | `LinkButton`, `Section` — the ones in use so far, copied from `art` |
| `src/components/ui/states.jsx` | `Loading`, `ErrorNote`, `Empty`: the three states every list and detail page owes the reader |
| `src/index.css` | the semantic colour tokens (light and dark), the fonts, the radii |
| `src/pages/` | one page per file |

There is no route guard and no `/edit` prefix: Cloudflare Access gates the
whole hostname, so every page is the owner's.

**Colours are semantic tokens only** — `bg-surface`, `text-text-muted`,
`text-brand` — declared in `src/index.css`, never a numbered grey or a raw hex
in a component. `src/theme-tokens.test.js` fails on one. Dark mode is the
palette blocks in `index.css` and nothing else.

**The navigation** is one entry, 首頁, from `lib/nav.js`; each module adds its
own. On a desktop it is a top bar with the 健 mark linking home; on a phone it
is a bar fixed to the bottom of the screen, each entry at least 3.5rem wide,
scrolling sideways when the entries outgrow the screen. The active entry is
marked `aria-current="page"` and styled from that attribute.

## Pages

| Route | Page |
| --- | --- |
| `/` | 健康: an empty state saying the app has no features yet, and 狀態, which reads `/api/health` and says 伺服器正常 or, with the status code, that the server cannot serve |
| any other | 找不到這一頁, with 回到首頁 |

## How the built bundle is served

**One process serves the API and the bundle, and nothing sits in front of it** —
cloudflared connects straight to uvicorn. `app/main.py` is the whole story:

- **`/assets/...`** is mounted as `StaticFiles`, when the build produced an
  `assets/` directory at all. Vite inlines every asset when the bundle is small
  enough, so the mount is conditional.
- **`/api/...`** is refused by the catch-all with a 404, even when
  unregistered, so a mistyped endpoint is not a 200 carrying the bundle. The
  health path `/api/health` is under the same prefix.
- **Any other path that names a real file inside the bundle is served as that
  file** — `favicon.svg`, `favicon.ico`, anything the build copies from
  `frontend/public/` to the root of `frontend_dist/`. The path is resolved and
  confined to the dist directory first, so `..%2F.env` cannot read a file
  beside the bundle.
- **Everything else is `index.html`**, so client-side routing works.

The health router is registered before the catch-all, so it cannot be
shadowed. When `frontend_dist/` does not exist the catch-all is not mounted at
all, and the API serves alone.

## The icon

`frontend/public/favicon.svg` is the cg1618 icon, the same artwork the other
apps carry, with `favicon.ico` beside it; `frontend/index.html` declares both,
the SVG first.

## After any frontend change

```bash
cd frontend && npm run build               # writes frontend_dist/ for uvicorn
```

uvicorn on 8004 serves the prebuilt bundle; the Vite dev server on 5177 does
not use it, and proxies `/api` to 8004. A change that appears on one port only
is a stale build.
