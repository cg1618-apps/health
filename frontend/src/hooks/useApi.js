// Thin wrappers over TanStack Query so that no component builds a query key or
// a fetch call by hand. The cache key is an array of [url, params], which is
// what makes a filter change a refetch rather than a stale render. art's
// shape; its useApiMutation arrives with the first page that writes.

import { useQuery } from '@tanstack/react-query'

import { buildUrl, fetchJson } from '../api/client'

export function useApiQuery(url, params, options = {}) {
  return useQuery({
    queryKey: [url, params ?? null],
    queryFn: () => fetchJson(buildUrl(url, params)),
    staleTime: 30_000,
    ...options,
  })
}
