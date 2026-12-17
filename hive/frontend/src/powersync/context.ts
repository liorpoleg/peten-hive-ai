import { type wrapPowerSyncWithDrizzle } from "@powersync/drizzle-driver";
import { type PowerSyncDatabase } from "@powersync/web";
import { createContext } from "react";

import type * as drizzleSchema from "./schema";

export type DrizzleDB = ReturnType<
  typeof wrapPowerSyncWithDrizzle<typeof drizzleSchema>
>;

export interface PowerSyncContextValue {
  db: DrizzleDB;
  powerSync: PowerSyncDatabase;
}

export const PowerSyncDBContext = createContext<PowerSyncContextValue | null>(null);
