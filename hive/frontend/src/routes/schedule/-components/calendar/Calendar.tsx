import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import { format, getDay, parse, startOfWeek } from "date-fns";
import { enUS } from "date-fns/locale";
import { useCallback, useMemo } from "react";
import {
  Calendar,
  dateFnsLocalizer,
  View,
  type NavigateAction,
  type SlotInfo,
} from "react-big-calendar";
import withDragAndDrop, {
  type EventInteractionArgs,
} from "react-big-calendar/lib/addons/dragAndDrop";

import { IsraeliWorkWeek } from "src/routes/schedule/-components/calendar/IsraeliWorkWeek";
import type { CalendarEvent } from "src/routes/schedule/-components/calendar/types";

import "./calendar.scss";
import { CALENDAR_MESSAGES } from "./constants";
import { EventComponent } from "./EventComponent";

const DnDCalendar = withDragAndDrop<CalendarEvent>(Calendar);

const localizer = dateFnsLocalizer({
  format,
  parse,
  startOfWeek,
  getDay,
  locales: { "en-US": enUS },
});

const DEFAULT_SCROLL_HOUR = 7;

const makeTime = (hour: number, minute = 0) => {
  const d = new Date();
  d.setHours(hour, minute, 0, 0);
  return d;
};

export const HiveCalendar = ({
  events,
  date,
  view,
  onNavigate,
  editing,
  height = "75vh",
  zoomedIn = false,
  rtl = false,
}: {
  events: CalendarEvent[];
  date: Date;
  view: View;
  onNavigate?: (newDate: Date, view?: string, action?: NavigateAction) => void;
  editing?: {
    onSaveEvent: (event: CalendarEvent) => void;
    onEditEvent: (event: CalendarEvent) => void;
    onCreateEvent: (partial: Partial<CalendarEvent>) => void;
  };
  height?: string;
  zoomedIn?: boolean;
  rtl?: boolean;
}) => {
  const readOnly = !editing;
  const theme = useTheme();

  const isDayView = view === "day";

  const scrollToTime = useMemo(() => {
    const now = new Date();
    const hour = Math.min(now.getHours(), DEFAULT_SCROLL_HOUR);
    now.setHours(hour, 0, 0, 0);
    return now;
  }, []);

  const resources = useMemo(() => {
    if (!isDayView) return undefined;
    const roomMap = new Map<string, string>();
    for (const event of events) {
      if (event.room_id && event.room_name) {
        roomMap.set(event.room_id, event.room_name);
      }
    }
    const rooms = Array.from(roomMap, ([id, name]) => ({ id, name })).sort((a, b) =>
      a.name.localeCompare(b.name),
    );
    if (events.some((e) => !e.room_id)) {
      rooms.push({ id: "__unassigned__", name: "Unassigned" });
    }
    return rooms.length > 0 ? rooms : undefined;
  }, [isDayView, events]);

  const displayEvents = useMemo(
    () => (resources ? events.map((e) => ({ ...e, hideRoom: true })) : events),
    [resources, events],
  );

  const handleDoubleClickEvent = useCallback(
    (event: CalendarEvent) => {
      editing?.onEditEvent(event);
    },
    [editing],
  );

  const handleEventDrag = useCallback(
    (changes: EventInteractionArgs<CalendarEvent>): void => {
      if (readOnly) return;
      if (changes.event.locked) return;
      const updates: Partial<CalendarEvent> = {
        start: new Date(changes.start as Date),
        end: new Date(changes.end as Date),
      };

      if (changes.resourceId) {
        updates.room_id = String(changes.resourceId);
      }

      editing.onSaveEvent({ ...changes.event, ...updates });
    },
    [editing, readOnly],
  );

  const handleSlotSelect = useCallback(
    (slotInfo: SlotInfo): void => {
      if (readOnly) return;
      if (slotInfo.action === "click") return;

      const partial: Partial<CalendarEvent> = {
        start: slotInfo.start,
        end: slotInfo.end,
      };

      if (slotInfo.resourceId) {
        partial.room_id = String(slotInfo.resourceId);
      }

      editing.onCreateEvent(partial);
    },
    [editing, readOnly],
  );

  return (
    <Box
      sx={{
        "--cal-bg": theme.palette.background.default,
        "--cal-fg": theme.palette.text.primary,
        "--cal-border": theme.palette.divider,
        "--cal-muted": theme.palette.action.hover,
        "--cal-muted-fg": theme.palette.text.secondary,
        "--cal-primary": theme.palette.primary.main,
        "--cal-primary-fg": theme.palette.primary.contrastText,
        "--cal-card": theme.palette.background.paper,
        "--cal-destructive": theme.palette.error.main,
        "--cal-accent": theme.palette.action.selected,
        "--cal-accent-fg": theme.palette.text.primary,
        "--cal-ring": theme.palette.primary.light,
        "--cal-secondary": theme.palette.secondary.main,
        height,
      }}
    >
      <DnDCalendar
        dayLayoutAlgorithm="no-overlap"
        style={{ height: "100%" }}
        min={makeTime(0)}
        max={makeTime(23, 59)}
        scrollToTime={scrollToTime}
        step={5}
        timeslots={zoomedIn ? 2 : 12}
        localizer={localizer}
        messages={CALENDAR_MESSAGES}
        events={displayEvents}
        date={date}
        onNavigate={onNavigate}
        view={view}
        defaultView="day"
        views={{ day: true, week: true, work_week: IsraeliWorkWeek }}
        toolbar={false}
        selectable={!readOnly}
        onSelectSlot={readOnly ? undefined : handleSlotSelect}
        onDoubleClickEvent={handleDoubleClickEvent}
        draggableAccessor={(event) => !readOnly && !event.locked}
        resizableAccessor={(event) => !readOnly && !event.locked}
        onEventResize={readOnly ? undefined : handleEventDrag}
        onEventDrop={readOnly ? undefined : handleEventDrag}
        resources={resources}
        resourceIdAccessor={(r) => (r as { id: string }).id}
        resourceTitleAccessor={(r) => (r as { name: string }).name}
        resourceAccessor={(event) => event.room_id ?? "__unassigned__"}
        startAccessor="start"
        endAccessor="end"
        formats={{ timeGutterFormat: "HH:mm" }}
        components={{ event: EventComponent }}
        eventPropGetter={(event) => ({
          style: {
            padding: 0,
            border: "none",
            background: "none",
            boxShadow: "none",
            cursor: event.locked ? "not-allowed" : undefined,
          },
        })}
        rtl={rtl}
        showMultiDayTimes
      />
    </Box>
  );
};
