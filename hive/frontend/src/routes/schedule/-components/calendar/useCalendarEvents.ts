import { asc, eq } from "drizzle-orm";
import { useMemo } from "react";

import { useDrizzle, useDrizzleQuery } from "src/powersync/hooks";
import {
  course_subject,
  management_class,
  schedule_event as eventsTable,
  schedule_eventattendee,
  schedule_eventcategory,
  schedule_lesson,
} from "src/powersync/schema";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import type { CalendarEvent } from "./types";

const rawEventColumns = {
  id: eventsTable.id,
  title: eventsTable.title,
  start: eventsTable.start,
  end: eventsTable.end,
  category_id: eventsTable.category_id,
  room_id: eventsTable.room_id,
  lesson_id: eventsTable.lesson_id,
  subject_id: eventsTable.subject_id,
  description: eventsTable.description,
  hidden_from_students: eventsTable.hidden_from_students,
  locked: eventsTable.locked,
  // JOINed display fields from source tables
  category_name: schedule_eventcategory.name,
  category_color: schedule_eventcategory.color,
  category_has_lesson: schedule_eventcategory.has_lesson,
  subject_symbol: course_subject.symbol,
  subject_color: course_subject.color,
  room_name: management_class.name,
  lesson_name: schedule_lesson.name,
  module_id: schedule_lesson.module_id,
};

export const useCalendarEvents = () => {
  const db = useDrizzle();
  const { isSegel } = useImmutableUserData();

  const { data: rawEvents } = useDrizzleQuery(
    db
      .select(rawEventColumns)
      .from(eventsTable)
      .leftJoin(
        schedule_eventcategory,
        eq(eventsTable.category_id, schedule_eventcategory.id),
      )
      .leftJoin(course_subject, eq(eventsTable.subject_id, course_subject.id))
      .leftJoin(management_class, eq(eventsTable.room_id, management_class.id))
      .leftJoin(schedule_lesson, eq(eventsTable.lesson_id, schedule_lesson.id))
      .orderBy(asc(eventsTable.start)),
    {
      streams: isSegel
        ? [
            { name: "staff_schedule", waitForStream: true },
            { name: "staff_management", waitForStream: true },
            { name: "staff_course", waitForStream: true },
          ]
        : [{ name: "student_schedule", waitForStream: true }],
    },
  );

  // Separate reactive query for attendee class names per event
  const { data: rawAttendees } = useDrizzleQuery(
    db
      .select({
        event_id: schedule_eventattendee.event_id,
        class_name: management_class.name,
      })
      .from(schedule_eventattendee)
      .innerJoin(
        management_class,
        eq(schedule_eventattendee.attendee_class_id, management_class.id),
      ),
    {
      streams: isSegel
        ? [
            { name: "staff_schedule", waitForStream: true },
            { name: "staff_management", waitForStream: true },
          ]
        : [{ name: "student_schedule", waitForStream: true }],
    },
  );

  const events: CalendarEvent[] = useMemo(() => {
    // Build event_id → class names lookup
    const attendeeMap = new Map<string, string[]>();
    for (const row of rawAttendees) {
      const names = attendeeMap.get(row.event_id);
      if (names) {
        names.push(row.class_name);
      } else {
        attendeeMap.set(row.event_id, [row.class_name]);
      }
    }

    return rawEvents.map((row) => ({
      ...row,
      title: row.title ?? "",
      start: new Date(row.start),
      end: new Date(row.end),
      hidden_from_students: row.hidden_from_students === 1,
      locked: row.locked === 1,
      description: row.description ?? "",
      attendee_names: attendeeMap.get(row.id) ?? [],
    }));
  }, [rawEvents, rawAttendees]);

  return { events };
};
