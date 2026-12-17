import type {
  AbstractPowerSyncDatabase,
  CrudEntry,
  PowerSyncBackendConnector,
} from "@powersync/web";

/**
 * Maps PowerSync table names to Django REST API base paths.
 * Add entries here as more tables are synced via PowerSync.
 */
const TABLE_ENDPOINTS: Record<string, string> = {
  schedule_event: "/api/core/schedule/events",
  schedule_eventcategory: "/api/core/schedule/categories",
  schedule_eventattendee: "/api/core/schedule/event-attendees",
  schedule_eventinstructor: "/api/core/schedule/event-instructors",
  schedule_eventtag: "/api/core/schedule/event-tags",
  schedule_eventtagging: "/api/core/schedule/event-taggings",
  schedule_lesson: "/api/core/schedule/lessons",
};

interface CredentialsResponse {
  token: string;
  endpoint: string;
  expiresAt: number;
}

/**
 * Convert empty strings to null for FK fields.
 */
const sanitizePayload = (
  data: Record<string, unknown> | null | undefined,
): Record<string, unknown> => {
  if (!data) return {};
  const result: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(data)) {
    // Only convert empty strings to null for FK fields. Other fields (e.g. title)
    // legitimately use empty strings and the backend rejects null for them.
    result[key] = value === "" && key.endsWith("_id") ? null : value;
  }
  return result;
};

export class HiveConnector implements PowerSyncBackendConnector {
  constructor(private getToken: () => string | undefined) {}

  async fetchCredentials() {
    const token = this.getToken();
    const resp = await fetch("/api/core/powersync/token/", {
      headers: { Authorization: `Bearer ${token ?? ""}` },
    });
    if (!resp.ok) {
      const body = await resp.text();
      console.error("PowerSync: credentials fetch failed", resp.status, body);
      throw new Error(`Credentials fetch failed: ${resp.status}`);
    }
    const data = (await resp.json()) as CredentialsResponse;
    return {
      ...data,
      expiresAt: new Date(data.expiresAt * 1000),
    };
  }

  async uploadData(database: AbstractPowerSyncDatabase) {
    const batch = await database.getCrudBatch();
    if (!batch) return;

    const token = this.getToken();
    const headers: HeadersInit = {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token ?? ""}`,
    };

    let lastError: Error | null = null;

    for (const op of batch.crud) {
      const baseUrl = TABLE_ENDPOINTS[op.table];
      if (!baseUrl) {
        console.warn(
          `PowerSync: no endpoint configured for table "${op.table}", skipping`,
        );
        continue;
      }

      const resp = this.executeOp(op, baseUrl, headers);
      if (!resp) continue;

      const result = await resp;
      if (!result.ok) {
        const body = await result.text();
        const msg = `${String(op.op)} ${op.table} ${op.id}: ${result.status} - ${body}`;
        console.error(`PowerSync upload failed: ${msg}`);
        lastError = new Error(msg);
      }
    }

    // Complete the batch regardless of errors. PowerSync will reconcile
    // by rolling back optimistic data on next sync.
    await batch.complete();

    // Throw after completing so PowerSync surfaces the error via uploadError status.
    if (lastError) {
      throw lastError;
    }
  }

  private executeOp(
    op: CrudEntry,
    baseUrl: string,
    headers: HeadersInit,
  ): Promise<Response> | null {
    const opType = String(op.op);
    const payload = sanitizePayload(op.opData as Record<string, unknown>);
    if (opType === "PUT") {
      return fetch(`${baseUrl}/`, {
        method: "POST",
        headers,
        body: JSON.stringify({ ...payload, id: op.id }),
      });
    }
    if (opType === "PATCH") {
      return fetch(`${baseUrl}/${op.id}/`, {
        method: "PATCH",
        headers,
        body: JSON.stringify(payload),
      });
    }
    if (opType === "DELETE") {
      return fetch(`${baseUrl}/${op.id}/`, {
        method: "DELETE",
        headers,
      });
    }
    console.warn(`PowerSync: unknown op "${opType}", skipping`);
    return null;
  }
}
