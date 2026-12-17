import { toCompilableQuery } from "@powersync/drizzle-driver";
import { useQuery, useStatus } from "@powersync/react";
import { type PowerSyncDatabase } from "@powersync/web";
import { useContext } from "react";

import { type DrizzleDB, PowerSyncDBContext } from "./context";
import { type Stream } from "./streams";

export { useStatus as usePowerSyncStatus };

export const useDrizzle = (): DrizzleDB => {
  const ctx = useContext(PowerSyncDBContext);
  if (!ctx) throw new Error("useDrizzle must be used within PowerSyncProvider");
  return ctx.db;
};

export const usePowerSyncDb = (): PowerSyncDatabase => {
  const ctx = useContext(PowerSyncDBContext);
  if (!ctx) throw new Error("usePowerSyncDb must be used within PowerSyncProvider");
  return ctx.powerSync;
};

/**
 * Infer the row type from a Drizzle query builder's execute() return type.
 */
type QueryResult<Q> = Q extends { execute(): Promise<infer R> }
  ? R extends (infer U)[]
    ? U
    : never
  : Record<string, unknown>;

interface DrizzleQueryOptions {
  streams?: { name: Stream; waitForStream?: boolean }[];
}

/**
 * Wrapper around PowerSync's useQuery that accepts a Drizzle query.
 * Automatically infers result types from the Drizzle query builder.
 */
export const useDrizzleQuery = <
  Q extends Parameters<typeof toCompilableQuery>[0] & {
    execute(): Promise<unknown[]>;
  },
>(
  query: Q,
  options?: DrizzleQueryOptions,
) =>
  // eslint-disable-next-line @typescript-eslint/no-unsafe-argument
  useQuery<QueryResult<Q>>(toCompilableQuery(query) as any, [], options);
