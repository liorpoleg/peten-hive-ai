import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import { createLazyFileRoute } from "@tanstack/react-router";
import { startOfDay } from "date-fns";
import { useMemo } from "react";

import { Protector } from "src/routes/login/-components/Protector";

import { HiveCalendar } from "./-components/calendar/Calendar";
import { useCalendarEvents } from "./-components/calendar/useCalendarEvents";

const KioskPage = () => {
  const theme = useTheme();
  const { events } = useCalendarEvents();
  const today = useMemo(() => startOfDay(new Date()), []);

  return (
    <Protector allowTeacher>
      <Box
        sx={{
          position: "fixed",
          inset: 0,
          zIndex: theme.zIndex.appBar + 1,
          bgcolor: theme.palette.background.default,
          display: "flex",
          flexDirection: "column",
        }}
      >
        <HiveCalendar events={events} date={today} view="day" height="100dvh" />
      </Box>
    </Protector>
  );
};

export const Route = createLazyFileRoute("/schedule/kiosk")({
  component: KioskPage,
});
