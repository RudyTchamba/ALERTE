import { keys } from '@/api/keys'
import { useApiQuery } from '@/api/hooks'
import type { ActionItem } from '@/api/types'
import type { FaultMode } from '@/api/loose'

/** Libellé lisible d'une action du catalogue (« municipal_safety » → « Assurer la sécurité… »). Le code reste en repli. */
export function useActionLabel() {
  const q = useApiQuery<ActionItem[]>(keys.actions, '/actions')
  return (code: string | null | undefined) => (code ? q.data?.find((a) => a.code === code)?.label ?? code.replaceAll('_', ' ') : '—')
}

/** Libellé lisible d'une panne simulée. */
export function useFaultLabel() {
  const q = useApiQuery<FaultMode[]>(keys.faultModes, '/fault-modes')
  return (code: string) => q.data?.find((f) => f.code === code)?.label ?? code.replaceAll('_', ' ')
}
