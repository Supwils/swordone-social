/**
 * The round selector; an unknown `?round=` value is shown as itself rather than silently as another round.
 * A round reads as its running number and local start time ("Round 25 · Dec 7, 2026, 8:00 PM"), not its id.
 * A round's failed cards are shown in its label: a round where every backend failed still counts as
 * completed under the pre-registered rule (>= 10 cards, any outcome), so the label is where it shows.
 */
import type { TFunction } from 'i18next';
import { useTranslation } from 'react-i18next';
import type { RoundListItem } from '@/features/lab/types';
import { formatAbsolute } from '@/lib/formatDate';
import s from './v2.module.css';

/** "Round 25" for a sweep, "Manual run" for a manual round. */
export function roundName(t: TFunction, number: number | null): string {
  return number !== null ? t('lab.v2.picker.number', { n: number }) : t('lab.v2.picker.manualRun');
}

export function roundOptionLabel(t: TFunction, r: RoundListItem): string {
  const parts = [roundName(t, r.number), formatAbsolute(r.startedAt)];
  if (r.backfill) parts.push(t('lab.v2.picker.backfilled'));
  if (r.failures > 0)
    parts.push(t('lab.v2.picker.failures', { failures: r.failures, cards: r.cards }));
  if (r.hasObservation) parts.push(t('lab.v2.picker.noted'));
  return parts.join(' · ');
}

export function RoundPicker({
  rounds,
  value,
  onChange,
}: {
  rounds: RoundListItem[];
  value: string;
  onChange: (roundId: string) => void;
}) {
  const { t } = useTranslation();
  const known = rounds.some((r) => r.roundId === value);
  return (
    <div className={s.pickerRow}>
      {/* A sibling label, not a wrapping one: a wrapping label's accessible name would include every option. */}
      <label htmlFor="lab-v2-round">{t('lab.v2.picker.label')}</label>
      <select id="lab-v2-round" value={value} onChange={(e) => onChange(e.target.value)}>
        {!known && <option value={value}>{value}</option>}
        {rounds.map((r) => (
          <option key={r.roundId} value={r.roundId}>
            {roundOptionLabel(t, r)}
          </option>
        ))}
      </select>
    </div>
  );
}
