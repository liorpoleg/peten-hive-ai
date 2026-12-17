import CalendarMonthIcon from "@mui/icons-material/CalendarMonth";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";

import { useScheduleEventsListSuspense } from "src/backend/api/core";
import { LessonEvent } from "src/routes/schedule/-components/LessonEvent";
export const LessonEvents = ({ id }: { id: number }) => {
  const { data: events } = useScheduleEventsListSuspense({ lesson__id: id });

  return (
    <Tooltip
      title={
        events.length > 0
          ? events.map((event) => (
              <Box key={JSON.stringify(event)} sx={{ m: 1 }}>
                <LessonEvent event={event} />
              </Box>
            ))
          : null
      }
    >
      <span>
        <IconButton color="primary" disabled={events.length == 0}>
          <CalendarMonthIcon />
        </IconButton>
      </span>
    </Tooltip>
  );
};
