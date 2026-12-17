import { wrapPowerSyncWithDrizzle } from "@powersync/drizzle-driver";
import { PowerSyncContext } from "@powersync/react";
import { ReactNode, useContext, useEffect, useMemo } from "react";

import { TokenContext } from "src/routes/login/-components/TokenContext";

import { HiveConnector } from "./connector";
import { PowerSyncDBContext } from "./context";
import { powerSyncDb } from "./db";
import * as drizzleSchema from "./schema";

export const PowerSyncProvider = ({ children }: { children: ReactNode }) => {
  const tokenContext = useContext(TokenContext);

  const connector = useMemo(
    () => new HiveConnector(() => tokenContext?.token?.access),
    [tokenContext?.token?.access],
  );

  const drizzleDb = useMemo(
    () => wrapPowerSyncWithDrizzle(powerSyncDb, { schema: drizzleSchema }),
    [],
  );

  const contextValue = useMemo(
    () => ({ db: drizzleDb, powerSync: powerSyncDb }),
    [drizzleDb],
  );

  useEffect(() => {
    if (!tokenContext?.token?.access) return;

    powerSyncDb.connect(connector).catch((err: unknown) => {
      console.error("PowerSync: connection failed", err);
    });

    return () => {
      powerSyncDb.disconnect();
    };
  }, [connector, tokenContext?.token?.access]);

  return (
    <PowerSyncContext value={powerSyncDb}>
      <PowerSyncDBContext value={contextValue}>{children}</PowerSyncDBContext>
    </PowerSyncContext>
  );
};
