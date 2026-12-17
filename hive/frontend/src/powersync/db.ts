import { PowerSyncDatabase } from "@powersync/web";

import { appSchema } from "./schema";

export const powerSyncDb = new PowerSyncDatabase({
  schema: appSchema,
  database: { dbFilename: "hive.db" },
});

/** Disconnect and clear the local PowerSync database. Call on logout. */
export const clearPowerSync = () => powerSyncDb.disconnectAndClear();

// Dev-only: expose for console debugging
if (import.meta.env.DEV) {
  Object.assign(window, { __ps: powerSyncDb });
}
