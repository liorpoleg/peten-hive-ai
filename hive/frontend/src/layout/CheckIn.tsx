import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { useDebouncedCallback } from "use-debounce";

import {
  useManagementUsersCheckInUpdate,
  useManagementUsersMePartialUpdate,
} from "src/backend/api/core";

const fetchWithTimeout = async (resource: string) => {
  const controller = new AbortController();
  const id = setTimeout(() => {
    controller.abort();
  }, 100);
  const response = await fetch(resource, { signal: controller.signal });
  clearTimeout(id);
  return response;
};

type CheckInResponse = { active: boolean; hostname: string } | { error: string };

export const CheckIn = () => {
  const interval = 30000;
  const url = import.meta.env.HIVE_CHECK_IN_URL;
  const checkInMutation = useManagementUsersCheckInUpdate();
  const userMutation = useManagementUsersMePartialUpdate();

  const { data, dataUpdatedAt } = useQuery({
    queryKey: ["is_active"],
    queryFn: () =>
      fetchWithTimeout(url).then((res) => res.json() as Promise<CheckInResponse>),
    refetchInterval: interval,
    retry: false,
    refetchIntervalInBackground: true,
    enabled: !!url,
  });

  const hostname = useRef("");

  const debouncedActiveCallback = useDebouncedCallback(
    () => {
      const active = data && "active" in data ? data.active : false;
      if (active) {
        checkInMutation.mutate();
      }
    },
    interval,
    { leading: true },
  );

  useEffect(() => {
    debouncedActiveCallback();
  }, [debouncedActiveCallback, dataUpdatedAt]);

  useEffect(() => {
    // disconnected RDP sessions don't remember the remote hostname,
    // so the check in script incorrectly returns the local hostname and we should ignore it
    const active = data && "active" in data ? data.active : false;
    if (!active) return;

    const newHostname = data && "hostname" in data ? data.hostname : "";
    if (hostname.current != newHostname) {
      userMutation.mutate({ data: { hostname: newHostname } });
      hostname.current = newHostname;
    }
  }, [data, userMutation]);

  return null;
};
