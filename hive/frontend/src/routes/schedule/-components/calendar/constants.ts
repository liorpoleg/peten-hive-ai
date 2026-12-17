import { type Messages } from "react-big-calendar";

import type { CalendarEvent } from "./types";

export const CALENDAR_MESSAGES: Messages<CalendarEvent> = {
  date: "Date",
  time: "Time",
  event: "Event",
  allDay: "",
  week: "Week",
  work_week: "Work Week",
  day: "Day",
  month: "Month",
  previous: "Back",
  next: "Next",
  yesterday: "Yesterday",
  tomorrow: "Tomorrow",
  today: "Today",
  agenda: "Agenda",
  noEventsInRange: "No events in this range.",
  showMore: undefined,
};
