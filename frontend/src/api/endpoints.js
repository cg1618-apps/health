// The single source of URL truth. Import these instead of hardcoding
// '/api/...' strings in components.
//
// Each group's `list()` is also its RESOURCE PREFIX, the shape art and food
// use; a module adds its group here. There is no /api/edit write prefix as in
// food: health is behind Cloudflare Access as a whole, so reads and writes
// share one path.

const API = '/api'

export const endpoints = {
  // Whether the app can serve: 200 { status: 'ok' } or 503
  // { status: 'unavailable' }. See docs/api.md.
  health: () => `${API}/health`,
}
