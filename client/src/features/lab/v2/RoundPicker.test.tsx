import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import '@/i18n';
import type { RoundListItem } from '@/features/lab/types';
import { formatAbsolute } from '@/lib/formatDate';
import { RoundPicker } from './RoundPicker';

const STARTED = formatAbsolute('2026-11-11T02:37:57.000Z');

afterEach(cleanup);

const round = (over: Partial<RoundListItem> = {}): RoundListItem => ({
  roundId: '20261111T023757Z-r',
  kind: 'sweep',
  startedAt: '2026-11-11T02:37:57.000Z',
  ordinal: null,
  number: 13,
  completed: true,
  cards: 20,
  posts: 0,
  failures: 20,
  hasObservation: false,
  backfill: null,
  ...over,
});

describe('RoundPicker', () => {
  it('names the failed cards of a round where backends failed', () => {
    render(<RoundPicker rounds={[round()]} value="20261111T023757Z-r" onChange={vi.fn()} />);
    expect(screen.getByRole('option').textContent).toBe(`Round 13 · ${STARTED} · 20/20 failed`);
  });

  it('says nothing about failures when a round had none', () => {
    render(
      <RoundPicker
        rounds={[round({ failures: 0, ordinal: 12, hasObservation: true })]}
        value="20261111T023757Z-r"
        onChange={vi.fn()}
      />,
    );
    expect(screen.getByRole('option').textContent).toBe(`Round 13 · ${STARTED} · note`);
  });

  it('marks a backfilled round and names a manual one without a number', () => {
    render(
      <RoundPicker
        rounds={[
          round({ failures: 0, backfill: { ranOn: '2026-12-08' } }),
          round({ roundId: '20261111T050000Z-m', kind: 'manual', number: null, failures: 0 }),
        ]}
        value="20261111T023757Z-r"
        onChange={vi.fn()}
      />,
    );
    expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual([
      `Round 13 · ${STARTED} · backfilled`,
      `Manual run · ${STARTED}`,
    ]);
  });

  it('shows an unknown ?round= value as itself', () => {
    render(<RoundPicker rounds={[round()]} value="20990101T000000Z-r" onChange={vi.fn()} />);
    expect(screen.getAllByRole('option')[0].textContent).toBe('20990101T000000Z-r');
  });
});
