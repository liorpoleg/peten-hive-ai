import { useDeferredValue } from "react";

import type { QueryKey, UseQueryOptions } from "@tanstack/react-query";

export const useMutator = <TQueryFnData, TError, TData>({
  queryKey,
  ...params
}: UseQueryOptions<TQueryFnData, TError, TData> & { queryKey: QueryKey }) => {
  // QueryKey starts with entire URL as the first key.
  // Split it into the URL structure to allow invalidating paths etc.
  const [keyUrl, ...keyParams] = queryKey;
  const splitKeyURL = (keyUrl as string).split("/").filter(Boolean);
  const mutatedQueryKey = [...splitKeyURL, ...keyParams];

  // If session needs to be refetched, retry the query.
  const retry = (_: number, error: TError) => {
    if (
      error &&
      typeof error === "object" &&
      "status" in error &&
      error.status == 419
    ) {
      return true;
    }
    return false;
  };

  const query = useDeferredValue({ queryKey: mutatedQueryKey, retry, ...params });

  return query;
};

// eslint-disable-next-line import/no-default-export
export default useMutator;
