/**
 * PowerSync integration test infrastructure.
 *
 * Handles connecting to the real PowerSync service, syncing, and providing
 * a drizzle database instance. Knows nothing about specific users or test data.
 *
 * Prerequisites:
 * - All services running (docker compose up, including powersync)
 * - Test data seeded (manage.py e2e_db)
 */

import { mkdir } from "node:fs/promises";
import os from "node:os";
import path from "node:path";

import { wrapPowerSyncWithDrizzle } from "@powersync/drizzle-driver";
import { PowerSyncBackendConnector, PowerSyncDatabase } from "@powersync/node";

import * as drizzleSchema from "src/powersync/schema";
import { appSchema } from "src/powersync/schema";

process.env.NODE_TLS_REJECT_UNAUTHORIZED = "0";

const HIVE_API = "http://core:3000";
const PS_ENDPOINT = "http://powersync:8080";

export type DrizzleDb = ReturnType<
  typeof wrapPowerSyncWithDrizzle<typeof drizzleSchema>
>;

// ==================== Auth ====================

async function login(username: string, password: string): Promise<string> {
  const res = await fetch(`${HIVE_API}/token/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error(`Login failed for ${username}: ${res.status}`);
  const { access } = (await res.json()) as { access: string };
  return access;
}

// ==================== Connector ====================

class HiveTestConnector implements PowerSyncBackendConnector {
  constructor(private hiveToken: string) {}

  async fetchCredentials(): Promise<{ endpoint: string; token: string }> {
    const res = await fetch(`${HIVE_API}/powersync/token/`, {
      headers: { Authorization: `Bearer ${this.hiveToken}` },
    });
    if (!res.ok) throw new Error(`PowerSync token failed: ${res.status}`);
    const { token } = (await res.json()) as { token: string };
    return { endpoint: PS_ENDPOINT, token };
  }

  async uploadData(): Promise<void> {
    // Read-only connector for tests, no writes to sync back.
  }
}

// ==================== Streams ====================

// All streams defined in images/powersync/streams/*.yaml.
// Tests subscribe to every stream so that a permission error in any stream
// (e.g. staff-only) surfaces as a test failure regardless of which suite runs.
const ALL_STREAMS = [
  "staff_schedule",
  "student_schedule",
  "staff_course",
  "staff_management",
];

// ==================== Sync ====================

/**
 * Connect to PowerSync as a given user, wait for first sync, run a callback
 * with a drizzle database instance, then disconnect and clear.
 */
export async function withSyncedDb<T>(
  username: string,
  password: string,
  fn: (db: DrizzleDb) => Promise<T>,
): Promise<T> {
  const hiveToken = await login(username, password);

  const dbDir = path.join(os.tmpdir(), "hive-powersync-tests");
  await mkdir(dbDir, { recursive: true }).catch(() => undefined);

  const dbFilename = path.join(dbDir, `${username}.db`);

  const psDb = new PowerSyncDatabase({
    schema: appSchema,
    database: { dbFilename },
  });

  try {
    await psDb.connect(new HiveTestConnector(hiveToken));

    const subs = await Promise.all(
      ALL_STREAMS.map((name) => psDb.syncStream(name).subscribe()),
    );
    await Promise.all(subs.map((s) => s.waitForFirstSync()));

    const drizzleDb = wrapPowerSyncWithDrizzle(psDb, { schema: drizzleSchema });
    return await fn(drizzleDb);
  } finally {
    await psDb.disconnectAndClear().catch(() => undefined);
  }
}
