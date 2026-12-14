/**
 * `RoundDigest` — one round in plain terms (lab v2 §6): outcomes per arm,
 * highlights, conversations, interactions, who dreamed (with the 最近 diff
 * when the dream filed one) and which new words spread. Every number comes
 * from `GET /agents/rounds/:roundId`, computed from stored rows; nothing here
 * is model-written.
 *
 * Each arm names the model its cards actually ran on (`armModels`). After the
 * freeze the arms run newer models than the pre-registered pins, so those cycles
 * are marked exploratory in plain words rather than as red "mismatches", and a
 * dream by such an arm is labelled with the model family that ran, not the arm.
 * A backfilled round says so above everything else.
 */
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { Card } from '@/components/primitives';
import type { RoundDigestDTO } from '@/features/lab/types';
import type { ArmId, RoundListItem } from '@/features/lab/types';
import { ArmName } from '@/features/lab/metrics/ArmName';
import { ARM_COLOR, ARM_IDS } from '@/features/lab/metrics/armColors';
import { fmtNum } from '@/features/lab/metrics/format';
import metricStyles from '@/features/lab/metrics/metrics.module.css';
import { formatAbsolute } from '@/lib/formatDate';
import { modelFamily } from '@/lib/modelFamily';
import { roundName } from './RoundPicker';
import s from './v2.module.css';

type PostRef = RoundDigestDTO['highlights']['mostInCharacter'][number];
type RecentDiff = NonNullable<RoundDigestDTO['changes']['dreams'][number]['recent']>;

const userPath = (username: string) => `/u/${encodeURIComponent(username)}`;
/** `claude:claude-sonnet-5-5` -> `claude-sonnet-5-5`; a bare backend stays as it is. */
const modelOnly = (backendModel: string) => backendModel.slice(backendModel.indexOf(':') + 1);
const postPath = (postId: string) => `/p/${encodeURIComponent(postId)}`;

/**
 * A dream's 最近 change as plain text: the list as written (kept items plain,
 * new ones marked `+`), then the items it dropped, struck through.
 */
function RecentChange({ recent, label }: { recent: RecentDiff; label: string }) {
  const before = new Set(recent.before);
  const after = new Set(recent.after);
  const removed = recent.before.filter((item) => !after.has(item));
  return (
    <ul className={s.recentDiff} aria-label={label}>
      {recent.after.map((item, i) => (
        <li key={`a${i}`}>{before.has(item) ? item : `+ ${item}`}</li>
      ))}
      {removed.map((item, i) => (
        <li key={`r${i}`}>
          <del>{item}</del>
        </li>
      ))}
    </ul>
  );
}

export function RoundDigest({
  digest,
  listItem,
}: {
  digest: RoundDigestDTO;
  /** The round's row in the list, for its running number; absent for a round past the list. */
  listItem?: RoundListItem;
}) {
  const { t } = useTranslation();
  const postById = new Map(digest.posts.map((p) => [p.postId, p]));
  const { highlights, interactions, changes } = digest;
  const startedAt = formatAbsolute(digest.round.startedAt);

  /** The arm, or the family of the model it ran when that was not its pinned one. */
  const ranAs = (arm: ArmId) => {
    const models = digest.armModels[arm];
    if (digest.outcomes[arm].deviations === 0 || models.length !== 1) return <ArmName arm={arm} />;
    return (
      <>
        <span className={metricStyles.dot} style={{ background: ARM_COLOR[arm] }} aria-hidden />
        {modelFamily(models[0]).label}
      </>
    );
  };

  const postLink = (ref: PostRef) => {
    const p = postById.get(ref.postId);
    return (
      <span className={s.postRef}>
        <Link to={userPath(ref.username)}>@{ref.username}</Link>{' '}
        <Link to={postPath(ref.postId)}>{p?.excerpt || ref.postId}</Link>
        {p && p.cardSim !== null && <span className={s.num}> {fmtNum(p.cardSim)}</span>}
      </span>
    );
  };

  const block = (title: string, testId: string, items: ReactNode[]) => (
    <div className={s.block} data-testid={testId}>
      <h3 className={s.blockTitle}>{title}</h3>
      {items.length === 0 ? (
        <p className={s.note}>{t('lab.v2.digest.none')}</p>
      ) : (
        <ol className={s.list}>{items}</ol>
      )}
    </div>
  );

  return (
    <Card as="section" className={s.digest}>
      <h2 className={s.sectionTitle}>
        {listItem
          ? t('lab.v2.digest.titleDated', {
              name: roundName(t, listItem.number),
              date: startedAt,
            })
          : digest.round.ordinal !== null
            ? t('lab.v2.digest.title', {
                ordinal: digest.round.ordinal,
                roundId: digest.round.roundId,
              })
            : t('lab.v2.digest.titleUnnumbered', { roundId: digest.round.roundId })}
      </h2>
      {listItem && (
        <p className={s.note}>
          {t('lab.v2.digest.roundIdLine', { roundId: digest.round.roundId })}
        </p>
      )}
      {digest.backfill && (
        <p role="note" className={s.banner}>
          {t('lab.v2.digest.backfill', { date: startedAt, ranOn: digest.backfill.ranOn })}
        </p>
      )}

      <div className={s.outcomes}>
        {ARM_IDS.map((arm) => {
          const o = digest.outcomes[arm];
          return (
            <div key={arm} className={s.outcome} data-testid={`outcome-${arm}`}>
              <span>
                <ArmName arm={arm} />
              </span>
              {digest.armModels[arm].length > 0 && (
                <span className={s.note}>
                  {t('lab.v2.digest.model', {
                    models: digest.armModels[arm].map(modelOnly).join(', '),
                  })}
                </span>
              )}
              <span>{t('lab.v2.digest.cards', { count: o.cards })}</span>
              <span>{t('lab.v2.digest.landed', { landed: o.landed, count: o.attempted })}</span>
              {o.failures > 0 && (
                <span className={s.warn}>{t('lab.v2.digest.failures', { n: o.failures })}</span>
              )}
              {o.missing > 0 && (
                <span className={s.warn}>{t('lab.v2.digest.missing', { n: o.missing })}</span>
              )}
              {o.dreams > 0 && <span>{t('lab.v2.digest.dreams', { n: o.dreams })}</span>}
              {o.guardDrops > 0 && (
                <span>{t('lab.v2.digest.guardDrops', { count: o.guardDrops })}</span>
              )}
              {o.missingPostVectors > 0 && (
                <span>{t('lab.v2.digest.missingVectors', { n: o.missingPostVectors })}</span>
              )}
              {o.deviations > 0 && (
                <span className={s.note}>{t('lab.v2.digest.offPin', { count: o.deviations })}</span>
              )}
            </div>
          );
        })}
      </div>

      <div className={s.grid}>
        {block(
          t('lab.v2.digest.mostIn'),
          'most-in',
          highlights.mostInCharacter.map((r) => <li key={r.postId}>{postLink(r)}</li>),
        )}
        {block(
          t('lab.v2.digest.leastIn'),
          'least-in',
          highlights.leastInCharacter.map((r) => <li key={r.postId}>{postLink(r)}</li>),
        )}
        {block(
          t('lab.v2.digest.mostAlike'),
          'most-alike',
          highlights.mostAlike.map((m) => (
            <li key={`${m.a.postId}-${m.b.postId}`}>
              {postLink(m.a)} ↔ {postLink(m.b)} <span className={s.num}>{fmtNum(m.sim)}</span>
            </li>
          )),
        )}
        {block(
          t('lab.v2.digest.conversations'),
          'conversations',
          highlights.conversations.map((c) => (
            <li key={c.postId}>
              <Link to={postPath(c.postId)}>{c.participants.map((u) => `@${u}`).join(' · ')}</Link>{' '}
              <span className={s.num}>{t('lab.v2.digest.comments', { count: c.comments })}</span>
              {c.crossArm && <span className={s.badge}>{t('lab.v2.digest.crossArm')}</span>}
            </li>
          )),
        )}
      </div>

      <p className={s.note}>
        {t('lab.v2.digest.interactions', {
          count: interactions.total,
          cross: interactions.crossArm,
          within: interactions.withinArm,
        })}
      </p>

      <div className={s.grid}>
        {block(
          t('lab.v2.digest.dreamsTitle'),
          'dreams',
          changes.dreams.map((d) => (
            <li key={`${d.username}-${d.capturedAt}`}>
              <Link to={userPath(d.username)}>@{d.username}</Link> {ranAs(d.arm)}{' '}
              <span className={s.num}>
                {t('lab.v2.digest.drift', { v: fmtNum(d.driftFromPrev) })}
              </span>
              {d.recent && (
                <RecentChange
                  recent={d.recent}
                  label={t('lab.v2.digest.recentChange', { username: d.username })}
                />
              )}
            </li>
          )),
        )}
        {block(
          t('lab.v2.digest.newWords'),
          'new-words',
          changes.newWords.map((w) => (
            <li key={w.token}>
              <strong>{w.token}</strong>{' '}
              <span className={s.note}>
                {t('lab.v2.digest.adoptedBy', {
                  origin: w.origin,
                  adopters: w.adopters.map((u) => `@${u}`).join(', '),
                })}
              </span>
            </li>
          )),
        )}
      </div>
    </Card>
  );
}
