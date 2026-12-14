/**
 * Rounds that were run late, back to back, with a skewed clock.
 *
 * The seven sweeps dated 2026-11-25 … 12-07 (every two days, 20:00 Pacific)
 * ran on 2026-12-08 under `agent/scripts/backfill-rounds.sh`; their server
 * timestamps were then shifted to the dates they stand in for
 * (`server/scripts/backfill-shift.ts`, docs/13-observation-lab.md 2026-12-08).
 * Nothing in the stored rows marks this, so the list is a dated constant, like
 * the roster: the round ids come from `agent/.agent-state/backfill-ledger.tsv`.
 * The lab shows it so a reader does not take their spacing for real time.
 */

export interface Backfill {
  /** The real day the round ran (UTC date). */
  ranOn: string;
}

const BACKFILL_2026_12_08: Backfill = { ranOn: '2026-12-08' };

const BACKFILLED: ReadonlyMap<string, Backfill> = new Map(
  [
    '20261126T040018Z-r',
    '20261128T040025Z-r',
    '20261130T040025Z-r',
    '20261202T040025Z-r',
    '20261204T040025Z-r',
    '20261206T040025Z-r',
    '20261208T040025Z-r',
  ].map((id) => [id, BACKFILL_2026_12_08]),
);

/** The backfill a round belongs to, or null for a round that ran on its own date. */
export function backfillOf(roundId: string): Backfill | null {
  return BACKFILLED.get(roundId) ?? null;
}
