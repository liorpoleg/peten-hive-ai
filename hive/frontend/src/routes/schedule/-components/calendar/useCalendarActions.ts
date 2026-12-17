import { eq } from "drizzle-orm";
import { useCallback } from "react";

import { useDrizzle } from "src/powersync/hooks";
import { schedule_event as eventsTable } from "src/powersync/schema";

import type { CalendarEvent } from "./types";

export const useCalendarActions = () => {
  const db = useDrizzle();

  const createEvent = useCallback(
    async (partial: Partial<CalendarEvent>) => {
      await db.insert(eventsTable).values({
        id: partial.id ?? crypto.randomUUID(),
        title: partial.title ?? "",
        start: partial.start?.toISOString() ?? "",
        end: partial.end?.toISOString() ?? "",
        category_id: partial.category_id ?? null,
        room_id: partial.room_id ?? null,
        lesson_id: partial.lesson_id ?? null,
        description: partial.description ?? "",
        hidden_from_students: partial.hidden_from_students ? 1 : 0,
        locked: partial.locked ? 1 : 0,
      });
    },
    [db],
  );

  const updateEvent = useCallback(
    async (id: string, changes: Partial<CalendarEvent>) => {
      const set: Record<string, string | number | null> = {};
      if (changes.title !== undefined) set.title = changes.title;
      if (changes.start !== undefined) set.start = changes.start.toISOString();
      if (changes.end !== undefined) set.end = changes.end.toISOString();
      if (changes.category_id !== undefined) set.category_id = changes.category_id;
      if (changes.room_id !== undefined) set.room_id = changes.room_id;
      if (changes.lesson_id !== undefined) set.lesson_id = changes.lesson_id;
      if (changes.description !== undefined) set.description = changes.description;
      if (changes.hidden_from_students !== undefined)
        set.hidden_from_students = changes.hidden_from_students ? 1 : 0;
      if (changes.locked !== undefined) set.locked = changes.locked ? 1 : 0;

      if (Object.keys(set).length > 0) {
        await db.update(eventsTable).set(set).where(eq(eventsTable.id, id));
      }
    },
    [db],
  );

  const deleteEvent = useCallback(
    async (id: string) => {
      await db.delete(eventsTable).where(eq(eventsTable.id, id));
    },
    [db],
  );

  const moveEvent = useCallback(
    async (id: string, start: Date, end: Date, roomId?: string | null) => {
      const set: Record<string, string | null> = {
        start: start.toISOString(),
        end: end.toISOString(),
      };
      if (roomId !== undefined) set.room_id = roomId;
      await db.update(eventsTable).set(set).where(eq(eventsTable.id, id));
    },
    [db],
  );

  return { createEvent, updateEvent, deleteEvent, moveEvent };
};
