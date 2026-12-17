import { QueryKey, UseQueryOptions, UseQueryResult } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";

import {
  useAssignmentsLatestList,
  useHelpLatestList,
  useManagementUsersListSuspense,
  useTimeRetrieve,
} from "src/backend/api/core";
import {
  AssignmentsLatestListParams,
  HelpLatestListParams,
} from "src/backend/api/core.schemas";
import { Boundary } from "src/components/Boundary";
import { messageWorker } from "src/layout/notifications/messageWorker";
import { helpTypeNames } from "src/routes/(help)/-components/utils";
import { WorkerMessage } from "src/worker";

export interface NotificationsProps {
  classroom?: number;
  mentor?: number;
  user?: number;
}

type LatestHook<T, TParams extends Record<string, any>> = (
  params: TParams & { last_staff_updated__gt?: string },
  options?: { query?: Partial<UseQueryOptions<T[]>> },
) => UseQueryResult<T[]> & { queryKey: QueryKey };

const LatestNotifications = <
  T extends { last_staff_updated: string },
  TParams extends Record<string, any>,
>({
  useLatestHook,
  baseQueryParams,
  makeMessage,
}: {
  useLatestHook: LatestHook<T, TParams>;
  baseQueryParams: TParams;
  makeMessage: (items: T[]) => WorkerMessage;
}) => {
  const { current: mountTime } = useRef(Date.now());

  const [lastUpdatedTime, setLastUpdatedTime] = useState<string>();

  const { data: startTime } = useTimeRetrieve({
    query: {
      staleTime: Infinity,
      // adding mountTime to the query key so we won't get a cached result (until the fetch is done)
      queryKey: ["api", "core", "time", { mountTime }],
    },
  });

  useEffect(() => {
    setLastUpdatedTime(startTime);
  }, [startTime]);

  const { data: newItems } = useLatestHook(
    {
      ...baseQueryParams,
      ...(lastUpdatedTime ? { last_staff_updated__gt: lastUpdatedTime } : {}),
    },
    {
      query: {
        refetchInterval: 10000,
        refetchIntervalInBackground: true,
        staleTime: Infinity, // no need to refetch because of staleness when we have refetchInterval
        enabled: lastUpdatedTime !== undefined,
      },
    },
  );

  useEffect(() => {
    if (newItems === undefined) return;

    messageWorker(makeMessage(newItems));

    if (newItems.length > 0) {
      setLastUpdatedTime(newItems[newItems.length - 1].last_staff_updated);
    }
  }, [newItems, makeMessage]);

  return null;
};

export const HelpNotifications = ({
  classroom,
  mentor,
  user,
}: NotificationsProps) => {
  const baseQueryParams: HelpLatestListParams = {
    ...(classroom ? { user__classes__id: classroom } : {}),
    ...(mentor ? { user__mentor__id: mentor } : {}),
    ...(user ? { user__id__in: [user] } : {}),
    help_type__in: helpTypeNames,
  };

  return (
    <LatestNotifications
      useLatestHook={useHelpLatestList}
      baseQueryParams={baseQueryParams}
      makeMessage={(items) => ({ type: "mentor/helps", helps: items })}
    />
  );
};

export const AssignmentNotifications = ({
  classroom,
  mentor,
  user,
}: NotificationsProps) => {
  const baseQueryParams: AssignmentsLatestListParams = {
    ...(classroom ? { user__classes__id: classroom } : {}),
    ...(mentor ? { user__mentor__id: mentor } : {}),
    ...(user ? { user__id__in: [user] } : {}),
  };

  return (
    <LatestNotifications
      useLatestHook={useAssignmentsLatestList}
      baseQueryParams={baseQueryParams}
      makeMessage={(items) => ({ type: "mentor/submissions", submissions: items })}
    />
  );
};

export const UserStatusNotifications = ({
  classroom,
  mentor,
  user,
}: NotificationsProps) => {
  const { data: users } = useManagementUsersListSuspense(
    {
      ...(classroom ? { classes__id__in: [classroom] } : {}),
      ...(mentor ? { mentor__id: mentor } : {}),
      ...(user ? { id__in: [user] } : {}),
    },
    {
      query: {
        refetchInterval: 10000,
        refetchIntervalInBackground: true,
      },
    },
  );

  useEffect(() => {
    messageWorker({ type: "mentor/statuses", users });
  }, [users]);

  return null;
};

export const MentorNotifications = (props: NotificationsProps) => (
  <>
    <HelpNotifications {...props} />
    <AssignmentNotifications {...props} />
    {/* Use Boundary because UserStatusNotifications uses use*Suspense() */}
    <Boundary>
      <UserStatusNotifications {...props} />
    </Boundary>
  </>
);
