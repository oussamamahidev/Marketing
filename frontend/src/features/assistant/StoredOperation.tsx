import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useRuntime, useScope } from '../../app/context';
import { ApiError } from '../../shared/api/errors';
import { ErrorState, PageSkeleton, StatusBadge } from '../../shared/ui/components';
import { decodeResult } from './contracts';
import { AssistantResult } from './Results';
export function StoredOperation({
  threadId,
  operationId,
}: {
  threadId: string;
  operationId: string;
}) {
  const [opened, setOpened] = useState(false),
    { assistant } = useRuntime(),
    scope = useScope();
  const receipt = useQuery({
    queryKey: [...scope, 'stored-assistant-operation', threadId, operationId],
    enabled: opened,
    queryFn: async ({ signal }) => {
      const value = await assistant.api.operation(threadId, operationId, signal);
      return {
        receipt: value,
        decoded: value.result ? decodeResult(value.intent, value.result) : undefined,
      };
    },
    retry: false,
  });
  return (
    <div className="stored-operation">
      <button className="text-button" aria-expanded={opened} onClick={() => setOpened(!opened)}>
        {opened ? 'Hide saved operation' : 'Inspect saved operation'}
      </button>
      {opened &&
        (receipt.isPending ? (
          <PageSkeleton label="Reading durable operation" />
        ) : receipt.isError ? (
          <ErrorState
            error={receipt.error}
            retry={() => {
              void receipt.refetch();
            }}
          />
        ) : (
          <>
            <p className="support-id">Operation: {operationId}</p>
            <StatusBadge value={receipt.data.receipt.status} namespace="Saved operation" />
            {receipt.data.receipt.failure_code && (
              <ErrorState error={new ApiError(receipt.data.receipt.failure_code)} />
            )}
            {receipt.data.decoded && <AssistantResult result={receipt.data.decoded} />}
            {receipt.data.receipt.status === 'RUNNING' && (
              <p className="fine-print">
                The receipt remains running. Closing this view does not cancel server work.
              </p>
            )}
            <button
              className="text-button"
              disabled={receipt.isFetching}
              onClick={() => {
                void receipt.refetch();
              }}
            >
              Refresh saved operation
            </button>
          </>
        ))}
    </div>
  );
}
