import { describe, expect, it } from 'vitest';
import { bodies, frame, operationId, result } from '../../test/assistantData';
import { messageBody, decodeFrame, decodeResult, resultEnvelope } from './contracts';
import { notification, notificationId } from '../../test/assistantData';
import { notificationSchema, notificationTarget } from '../notifications/contracts';
import { connectionId } from '../../test/fixtures';
import { campaignId } from '../../test/monitoringData';
import { SseParser } from './sse';
describe('four exact immutable bodies', () => {
  it.each(Object.entries(bodies))(
    'accepts %s and has no extra instruction or tool field',
    (_intent, body) => {
      expect(messageBody.parse(body)).toEqual(body);
      expect(messageBody.safeParse({ ...body, tool: 'publish' }).success).toBe(false);
    },
  );
  it.each(['approve', 'publish', 'pause', 'resume', 'chat'])(
    'rejects financial/free-form intent %s',
    (intent) =>
      expect(messageBody.safeParse({ ...bodies.explain_campaign, intent }).success).toBe(false),
  );
  it('rejects misplaced dates/proposal and empty instructions', () => {
    for (const body of [
      { ...bodies.explain_campaign, date_start: '2026-10-01' },
      { ...bodies.list_recommendations, proposal: bodies.start_proposal.proposal },
      { ...bodies.start_proposal, campaign_id: campaignId },
      {
        ...bodies.start_proposal,
        proposal: { ...bodies.start_proposal.proposal, instructions: 'extra' },
      },
      { ...bodies.inspect_metrics, date_end: '2026-10-01' },
      { ...bodies.explain_campaign, text: '   ' },
      { ...bodies.explain_campaign, campaign_id: '' },
    ])
      expect(messageBody.safeParse(body).success).toBe(false);
  });
  it('leaves long text boundaries to the configured server', () =>
    expect(
      messageBody.safeParse({ ...bodies.explain_campaign, text: 'a'.repeat(1001) }).success,
    ).toBe(true));
});
it.each(Object.keys(bodies) as (keyof typeof bodies)[])(
  'decodes the nested result for %s',
  (intent) => {
    const envelope = resultEnvelope.parse(result(intent));
    expect(decodeResult(intent, envelope, bodies[intent]).kind).toBe(
      {
        explain_campaign: 'campaign',
        inspect_metrics: 'metrics',
        list_recommendations: 'advice',
        start_proposal: 'proposal',
      }[intent],
    );
  },
);
it('matches event type, operation reference and frame sequence', () => {
  const frames: { id: string; event: string; data: string }[] = [];
  const parser = new SseParser((value) => frames.push(value));
  parser.push(new TextEncoder().encode(frame('status', { status: 'RUNNING' })));
  expect(decodeFrame(frames[0]!, operationId).type).toBe('status');
  for (const altered of [
    { ...frames[0]!, event: 'token' },
    { ...frames[0]!, id: operationId + ':x' },
    { ...frames[0]!, id: connectionId + ':0' },
  ])
    expect(() => decodeFrame(altered, operationId)).toThrow();
});
it('rejects inconsistent result event and foreign campaign data', () => {
  const answer = resultEnvelope.parse(result('explain_campaign'));
  expect(() => decodeResult('start_proposal', answer, bodies.start_proposal)).toThrow();
  expect(() =>
    decodeResult('explain_campaign', answer, {
      ...bodies.explain_campaign,
      campaign_id: connectionId,
    }),
  ).toThrow();
  expect(resultEnvelope.safeParse({ ...answer, executable: true }).success).toBe(false);
});
it('routes notifications using actual object semantics and no invented detail route', () => {
  expect(notificationTarget(notificationSchema.parse(notification))).toBe(
    `/campaigns/${campaignId}`,
  );
  expect(notificationTarget({ ...notification, kind: 'STOCK_RISK' })).toBe(
    `/campaigns/${campaignId}`,
  );
  expect(notificationTarget({ ...notification, kind: 'PUBLICATION_SUCCEEDED' })).toBe(
    `/campaigns/${campaignId}`,
  );
  expect(notificationTarget({ ...notification, kind: 'PUBLICATION_FAILED' })).toBe(
    `/proposals/${campaignId}`,
  );
  expect(
    notificationTarget({ ...notification, kind: 'CONNECTION_EXPIRED', object_id: connectionId }),
  ).toBe('/connections');
  expect(
    notificationTarget({
      ...notification,
      kind: 'ADMIN_DISABLED_WRITES',
      object_id: notificationId,
    }),
  ).toBeUndefined();
  expect(notificationTarget({ ...notification, object_id: null })).toBeUndefined();
});
