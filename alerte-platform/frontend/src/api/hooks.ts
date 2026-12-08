import { useMutation, useQuery, useQueryClient, type QueryKey } from '@tanstack/react-query'
import { api, ApiError, type Query } from './client'
import { keys } from './keys'

interface QueryOpts {
  query?: Query
  enabled?: boolean
  refetchInterval?: number | false
  token?: string | null
}

/** GET + cache. `path === null` disables the query. */
export function useApiQuery<T>(key: QueryKey, path: string | null, opts: QueryOpts = {}) {
  return useQuery<T, ApiError>({
    queryKey: key,
    queryFn: ({ signal }) => api.get<T>(path as string, { query: opts.query, signal, token: opts.token }),
    enabled: path !== null && (opts.enabled ?? true),
    refetchInterval: opts.refetchInterval,
  })
}

interface MutOpts<R, V> {
  invalidate?: readonly QueryKey[]
  onSuccess?: (data: R, vars: V) => void
  onError?: (e: ApiError) => void
}

export function useApiMutation<V, R = unknown>(fn: (vars: V) => Promise<R>, opts: MutOpts<R, V> = {}) {
  const qc = useQueryClient()
  return useMutation<R, ApiError, V>({
    mutationFn: fn,
    onSuccess: (data, vars) => {
      for (const k of opts.invalidate ?? []) void qc.invalidateQueries({ queryKey: k })
      opts.onSuccess?.(data, vars)
    },
    onError: (e) => opts.onError?.(e),
  })
}

/**
 * Liste des exercices. Par défaut, les exercices archivés sont masqués partout (accueil, galerie, salle, analyses…) :
 * ils restent en base, avec leur registre d'audit intact, et réapparaissent avec `includeArchived`.
 */
export function useExercises<T extends { state: string }>(includeArchived = false, path: string | null = '/exercises') {
  return useQuery<T[], ApiError, T[]>({
    queryKey: keys.exercises(),
    queryFn: ({ signal }) => api.get<T[]>(path as string, { signal }),
    enabled: path !== null,
    select: (rows) => (includeArchived ? rows : rows.filter((e) => e.state !== 'archived')),
  })
}
