# The frontend foundation is art's (food's), not media's

A deliberate divergence from the reference implementation, and the same one
`art` recorded: health's frontend is `art`'s, which is `food`'s — one
`client.js` that calls `fetch`, `endpoints.js`, `useApiQuery` over TanStack
Query, react-router 7, React 19, Tailwind 4 with `food`'s semantic tokens and
palette, Vitest, and oxlint. The versions are `art`'s, pinned through its
lockfile, minus the Markdown renderer this app does not use yet.

`media` runs React 18, react-router 6, ESLint and Prettier, and fetches with
`useEffect` on some pages — the older shape of the same ideas. All three newer
apps have moved off it, so copying `media` here would make health the odd one
out among the apps it most resembles, and would read as a fourth product.

The visual language is the point of copying whole: someone moving from `food`
or `art` to health should recognise the frame, the type and the controls. Only
the primitives this app uses so far are copied (`LinkButton`, `Section`, the
three states); the next one comes from `art` or `food` when it is needed,
rather than being invented.

Rejected:

- **`media`'s toolchain** (ESLint, Prettier, react-router 6) — see above.
- **A palette of health's own.** Four apps that look like four products is
  what the platform's house style exists to prevent.
