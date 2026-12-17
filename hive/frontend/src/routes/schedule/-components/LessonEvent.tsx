import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import { format } from "date-fns";

import { Event } from "src/backend/api/core.schemas";
import { Boundary } from "src/components/Boundary";

import { ClassLink } from "./ClassLink";

export const LessonEvent = ({ event }: { event: Event }) => (
  <Paper
    sx={{
      p: 1,
      bgcolor: event.color,
    }}
    elevation={4}
  >
    <Box sx={{ display: "block", mx: 0.5 }}>
      {event.start ? format(new Date(event.start), "dd/MM/yy HH:mm") : "??:??"} -{" "}
      {event.end ? format(new Date(event.end), "dd/MM/yy HH:mm") : "??:??"}
    </Box>
    <Typography variant="body1">{event.category_name}</Typography>
    {event.attendees.length > 0 && (
      <Boundary>
        <ClassLink attendees={event.attendees} />
      </Boundary>
    )}
  </Paper>
);
