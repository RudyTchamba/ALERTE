import { Bot, Globe2, HeartPulse, Megaphone, MessageSquareWarning, Scale, ShieldAlert, Timer, Tag, type LucideIcon } from 'lucide-react'

/** Étiquettes d'événement : une icône parlante pour chacune (le libellé et l'explication viennent de la traduction). */
export const TAG_ICON: Record<string, LucideIcon> = {
  life_risk: HeartPulse, rights_risk: Scale, harm_possible: ShieldAlert, ai_output_used_in_decision: Bot,
  public_communication: Megaphone, channel_abuse: MessageSquareWarning, foreign_actor: Globe2, time_critical: Timer,
}
export const TAGS = Object.keys(TAG_ICON)
export const tagIcon = (k: string): LucideIcon => TAG_ICON[k] ?? Tag
