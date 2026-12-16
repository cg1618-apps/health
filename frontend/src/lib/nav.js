// Frontend: the sections of the app and which one a path belongs to.
//
// art's (food's) shape. There is one section until the first module is
// designed; each module adds its entry here, and both navigation bars - the
// top bar on a desktop, the bottom bar on a phone (components/layout/
// Layout.jsx) - draw from this list.

export const SECTIONS = [{ key: 'home', label: '首頁', to: '/', prefixes: ['/'] }]

function underPrefix(pathname, prefix) {
  if (prefix === '/') return pathname === '/'
  return pathname === prefix || pathname.startsWith(`${prefix}/`)
}

/** The key of the section `pathname` belongs to, or null. */
export function activeSection(pathname) {
  const section = SECTIONS.find((s) => s.prefixes.some((p) => underPrefix(pathname, p)))
  return section ? section.key : null
}
