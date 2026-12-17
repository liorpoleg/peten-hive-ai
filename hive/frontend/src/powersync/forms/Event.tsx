import { format } from "date-fns";
import { eq } from "drizzle-orm";

import { DrizzleCreate } from "src/powersync/components/DrizzleCreate";
import { DrizzleEdit } from "src/powersync/components/DrizzleEdit";
import {
  type DrizzleCreateParams,
  type DrizzleEditParams,
} from "src/powersync/components/types";
import { useDrizzle, useDrizzleQuery } from "src/powersync/hooks";
import { JunctionDef, syncJunction } from "src/powersync/junction";
import {
  schedule_eventattendee,
  schedule_eventinstructor,
  schedule_eventtagging,
} from "src/powersync/schema";
import type { CalendarEvent } from "src/routes/schedule/-components/calendar/types";
import { useCalendarActions } from "src/routes/schedule/-components/calendar/useCalendarActions";

import { EventForm, type EventFormValues } from "./EventForm";

const defaultEventValues: EventFormValues = {
  title: "",
  start: "",
  end: "",
  category_id: "",
  room_id: "",
  lesson_id: "",
  description: "",
  hidden_from_students: false,
  locked: false,
  instructor_ids: [],
  tag_ids: [],
  attendee_class_ids: [],
};

const toFormDatetime = (d: Date | undefined | null) =>
  d ? format(d, "yyyy-MM-dd'T'HH:mm") : "";

const instructorJunction: JunctionDef = {
  table: schedule_eventinstructor,
  id: schedule_eventinstructor.id,
  parentCol: schedule_eventinstructor.event_id,
  relatedCol: schedule_eventinstructor.instructor_id,
};

const tagJunction: JunctionDef = {
  table: schedule_eventtagging,
  id: schedule_eventtagging.id,
  parentCol: schedule_eventtagging.event_id,
  relatedCol: schedule_eventtagging.tag_id,
};

const attendeeJunction: JunctionDef = {
  table: schedule_eventattendee,
  id: schedule_eventattendee.id,
  parentCol: schedule_eventattendee.event_id,
  relatedCol: schedule_eventattendee.attendee_class_id,
};

const useEventJunctionIds = (eventId: string) => {
  const db = useDrizzle();

  const { data: instructors } = useDrizzleQuery(
    db
      .select({ instructor_id: schedule_eventinstructor.instructor_id })
      .from(schedule_eventinstructor)
      .where(eq(schedule_eventinstructor.event_id, eventId)),
    {
      streams: [{ name: "staff_schedule", waitForStream: true }],
    },
  );

  const { data: tags } = useDrizzleQuery(
    db
      .select({ tag_id: schedule_eventtagging.tag_id })
      .from(schedule_eventtagging)
      .where(eq(schedule_eventtagging.event_id, eventId)),
    {
      streams: [{ name: "staff_schedule", waitForStream: true }],
    },
  );

  const { data: attendees } = useDrizzleQuery(
    db
      .select({ attendee_class_id: schedule_eventattendee.attendee_class_id })
      .from(schedule_eventattendee)
      .where(eq(schedule_eventattendee.event_id, eventId)),
    {
      streams: [{ name: "staff_schedule", waitForStream: true }],
    },
  );

  return {
    instructor_ids: instructors.map((r) => r.instructor_id),
    tag_ids: tags.map((r) => r.tag_id),
    attendee_class_ids: attendees.map((r) => r.attendee_class_id),
  };
};

export const EventEdit = ({
  event,
  onUpdate,
  onCancel,
  onDestroy,
}: { event: CalendarEvent } & DrizzleEditParams) => {
  const db = useDrizzle();
  const { updateEvent, deleteEvent } = useCalendarActions();
  const junctionIds = useEventJunctionIds(event.id);

  return (
    <DrizzleEdit
      data={{
        title: event.title,
        start: toFormDatetime(event.start),
        end: toFormDatetime(event.end),
        category_id: event.category_id ?? "",
        room_id: event.room_id ?? "",
        lesson_id: event.lesson_id ?? "",
        description: event.description,
        hidden_from_students: event.hidden_from_students,
        locked: event.locked,
        ...junctionIds,
      }}
      onSave={async (values: EventFormValues) => {
        await updateEvent(event.id, {
          title: values.title,
          start: new Date(values.start),
          end: new Date(values.end),
          category_id: values.category_id || null,
          room_id: values.room_id || null,
          lesson_id: values.lesson_id || null,
          description: values.description,
          hidden_from_students: values.hidden_from_students,
          locked: values.locked,
        });
        await syncJunction(db, instructorJunction, event.id, values.instructor_ids);
        await syncJunction(db, tagJunction, event.id, values.tag_ids);
        await syncJunction(
          db,
          attendeeJunction,
          event.id,
          values.attendee_class_ids,
        );
      }}
      onDestroy={async () => {
        await deleteEvent(event.id);
        onDestroy?.();
      }}
      onUpdate={onUpdate}
      onCancel={onCancel}
      Form={EventForm}
    />
  );
};

export const EventCreate = ({
  defaults,
  ...props
}: { defaults?: Partial<CalendarEvent> } & DrizzleCreateParams) => {
  const db = useDrizzle();
  const { createEvent } = useCalendarActions();

  return (
    <DrizzleCreate
      initialValues={{
        ...defaultEventValues,
        start: toFormDatetime(defaults?.start),
        end: toFormDatetime(defaults?.end),
        room_id: defaults?.room_id ?? "",
      }}
      cacheOverrides={{
        start: toFormDatetime(defaults?.start),
        end: toFormDatetime(defaults?.end),
        ...(defaults?.room_id !== undefined && { room_id: defaults.room_id }),
      }}
      onSave={async (values: EventFormValues) => {
        const eventId = crypto.randomUUID();
        await createEvent({
          id: eventId,
          title: values.title,
          start: new Date(values.start),
          end: new Date(values.end),
          category_id: values.category_id || null,
          room_id: values.room_id || null,
          lesson_id: values.lesson_id || null,
          description: values.description,
          hidden_from_students: values.hidden_from_students,
          locked: values.locked,
        });
        await syncJunction(db, instructorJunction, eventId, values.instructor_ids);
        await syncJunction(db, tagJunction, eventId, values.tag_ids);
        await syncJunction(db, attendeeJunction, eventId, values.attendee_class_ids);
        return eventId;
      }}
      formCacheName="event"
      Form={EventForm}
      {...props}
    />
  );
};
