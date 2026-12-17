import { eq, inArray } from "drizzle-orm";
import { type AnySQLiteColumn, type AnySQLiteTable } from "drizzle-orm/sqlite-core";

import { type DrizzleDB } from "./context";

export interface JunctionDef {
  table: AnySQLiteTable;
  id: AnySQLiteColumn;
  parentCol: AnySQLiteColumn;
  relatedCol: AnySQLiteColumn;
}

/**
 * Diff-sync a junction table: insert missing rows and delete removed ones.
 * Queries current state on-demand rather than relying on pre-fetched data,
 * so there are no stale-closure issues when called at form-submit time.
 */
export const syncJunction = async (
  db: DrizzleDB,
  { table, id, parentCol, relatedCol }: JunctionDef,
  parentId: string,
  newRelatedIds: string[],
): Promise<void> => {
  const rows = (await db
    .select({ id, relatedId: relatedCol })
    .from(table)
    .where(eq(parentCol, parentId))) as { id: string; relatedId: string }[];

  const currentSet = new Set(rows.map((r) => r.relatedId));
  const newSet = new Set(newRelatedIds);

  for (const relatedId of newRelatedIds.filter((v) => !currentSet.has(v))) {
    await db.insert(table).values({
      id: crypto.randomUUID(),
      [parentCol.name]: parentId,
      [relatedCol.name]: relatedId,
    } as Record<string, string>);
  }

  const toRemove = rows.filter((r) => !newSet.has(r.relatedId)).map((r) => r.id);
  if (toRemove.length > 0) {
    await db.delete(table).where(inArray(id, toRemove));
  }
};
