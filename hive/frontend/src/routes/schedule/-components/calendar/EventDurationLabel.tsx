import Chip from "@mui/material/Chip";
import Tooltip from "@mui/material/Tooltip";
import { format } from "date-fns";
import { useMemo } from "react";

import type { CalendarEvent } from "src/routes/schedule/-components/calendar/types";

import type { ChipProps } from "@mui/material/Chip";

export const EventDurationLabel = ({
  event,
  size,
}: {
  event: CalendarEvent;
  size?: ChipProps["size"];
}) => {
  const durationMinutes = useMemo(() => {
    const ms = event.end.getTime() - event.start.getTime();
    return Math.max(0, Math.round(ms / 60000));
  }, [event.start, event.end]);

  const hours = Math.floor(durationMinutes / 60);
  const minutes = durationMinutes % 60;

  const durationLabel =
    hours && minutes ? `${hours}h ${minutes}m` : hours ? `${hours}h` : `${minutes}m`;

  const startStr = format(event.start, "HH:mm");
  const endStr = format(event.end, "HH:mm");

  return (
    <Tooltip title={`${startStr} - ${endStr}`}>
      <Chip label={durationLabel} size={size ?? "small"} sx={{ color: "inherit" }} />
    </Tooltip>
  );
};
