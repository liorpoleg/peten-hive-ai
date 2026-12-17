/**
 * Responsive event component for React Big Calendar.
 *
 * Three size tiers based on available height:
 * - small (< H_SMALL): title only
 * - medium (< H_MEDIUM): title + chips in one row
 * - large: title, subject/location row, attendees row
 */
import ErrorIcon from "@mui/icons-material/Error";
import GroupsIcon from "@mui/icons-material/Groups";
import LockIcon from "@mui/icons-material/Lock";
import MenuBookIcon from "@mui/icons-material/MenuBook";
import PlaceIcon from "@mui/icons-material/Place";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";
import { alpha, useTheme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useCallback } from "react";
import { type EventProps } from "react-big-calendar";

import { Link } from "src/components/Links";
import { fromSqliteBool } from "src/powersync/components";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import {
  type CalendarEvent,
  EVENT_SIZE_THRESHOLDS,
} from "src/routes/schedule/-components/calendar/types";

import { EventDurationLabel } from "./EventDurationLabel";
import { useElementSize } from "./useElementSize";

const buildEventName = (event: CalendarEvent, isStudent: boolean): string => {
  const cat = event.category_name;
  if (isStudent) {
    return cat ?? "";
  }
  // Staff: category - title or category - lesson_name
  const detail = event.title ? event.title : (event.lesson_name ?? "");
  if (!cat) return detail || "";
  return detail ? `${cat} - ${detail}` : cat;
};

const chipSx = {
  color: "inherit",
  bgcolor: "rgba(255,255,255,0.2)",
  direction: "ltr",
  "& .MuiChip-icon": { color: "inherit" },
} as const;

const chipRow = {
  direction: "row",
  spacing: 0.5,
  flexWrap: "wrap",
  useFlexGap: true,
  sx: { rowGap: 0.3 },
} as const;

const chipRowNoWrap = {
  direction: "row",
  spacing: 0.5,
  useFlexGap: true,
  sx: {
    flexWrap: "nowrap",
    overflow: "hidden",
    "& .MuiChip-root": { flexShrink: 1, minWidth: 0 },
    "& .MuiChip-label": { overflow: "hidden", textOverflow: "ellipsis" },
  },
} as const;

const TitleLine = ({
  event,
  isStudent,
}: {
  event: CalendarEvent;
  isStudent: boolean;
}) => {
  const eventName = buildEventName(event, isStudent);
  return (
    <Typography
      variant="subtitle2"
      noWrap
      component="div"
      sx={{ fontWeight: "bold" }}
    >
      <Stack direction="row" gap={0.5} sx={{ direction: "rtl" }} alignItems="center">
        {event.locked && (
          <LockIcon sx={{ fontSize: "0.85rem", verticalAlign: "middle", mr: 0.3 }} />
        )}
        {!isStudent &&
          fromSqliteBool(event.category_has_lesson) &&
          !event.lesson_id && (
            <ErrorIcon color="error" sx={{ fontSize: "0.8rem" }} />
          )}
        {event.lesson_id ? (
          <Link
            to="/course/$subject/$module"
            params={{
              // if event has a lesson id - it must have a module and a subject
              // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
              subject: parseInt(event.subject_id!),
              // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
              module: parseInt(event.module_id!),
            }}
            underline="hover"
            color="inherit"
          >
            {eventName}
          </Link>
        ) : (
          eventName
        )}
        <EventDurationLabel event={event} />
      </Stack>
    </Typography>
  );
};

const SubjectLocationChips = ({ event }: { event: CalendarEvent }) => (
  <>
    {event.subject_symbol && (
      <Link
        to="/course/$subject"
        // if event has a lesson id - it must have a subject
        // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
        params={{ subject: parseInt(event.subject_id!) }}
        underline="hover"
        color="inherit"
      >
        <Chip
          icon={<MenuBookIcon />}
          label={event.subject_symbol}
          size="small"
          sx={chipSx}
          clickable
        />
      </Link>
    )}
    {!event.hideRoom && event.room_name && (
      <Chip icon={<PlaceIcon />} label={event.room_name} size="small" sx={chipSx} />
    )}
  </>
);

const AttendeeChips = ({ event }: { event: CalendarEvent }) => (
  <>
    {event.attendee_names.map((name) => (
      <Chip key={name} icon={<GroupsIcon />} label={name} size="small" sx={chipSx} />
    ))}
  </>
);

// --- Size variants ---

const SmallEvent = ({
  event,
  isStudent,
}: {
  event: CalendarEvent;
  isStudent: boolean;
}) => <TitleLine event={event} isStudent={isStudent} />;

const LocationChips = ({ event }: { event: CalendarEvent }) =>
  !event.hideRoom &&
  event.room_name && (
    <Chip icon={<PlaceIcon />} label={event.room_name} size="small" sx={chipSx} />
  );

const MediumEvent = ({
  event,
  isStudent,
}: {
  event: CalendarEvent;
  isStudent: boolean;
}) => (
  <Stack direction="column" spacing={0.3} sx={{ overflow: "hidden" }}>
    <TitleLine event={event} isStudent={isStudent} />
    <Stack {...chipRowNoWrap}>
      <LocationChips event={event} />
      <AttendeeChips event={event} />
    </Stack>
  </Stack>
);

const LargeEvent = ({
  event,
  isStudent,
}: {
  event: CalendarEvent;
  isStudent: boolean;
}) => (
  <Stack direction="column" spacing={0.3} sx={{ overflow: "hidden" }}>
    <TitleLine event={event} isStudent={isStudent} />
    <Stack {...chipRow}>
      <SubjectLocationChips event={event} />
    </Stack>
    {event.attendee_names.length > 0 && (
      <Stack {...chipRow}>
        <AttendeeChips event={event} />
      </Stack>
    )}
    {event.description && (
      <Typography
        variant="caption"
        display="block"
        noWrap
        sx={{ mt: 0.5, opacity: 0.8 }}
      >
        {event.description}
      </Typography>
    )}
  </Stack>
);

export const EventComponent = ({ event }: EventProps<CalendarEvent>) => {
  const theme = useTheme();
  const { isHanich } = useImmutableUserData();
  const { ref, size: containerSize, fontSize } = useElementSize<HTMLDivElement>();

  // react-big-calendar's DnD addon caches drag-handle state and may not
  // re-evaluate draggableAccessor when event data changes.  Block drag
  // initiation in the capture phase so the DnD mousedown handler never fires.
  const preventDrag = useCallback(
    (e: React.MouseEvent) => {
      if (event.locked) e.stopPropagation();
    },
    [event.locked],
  );

  // Resolve display color: subject color wins, else category color
  // eslint-disable-next-line @typescript-eslint/prefer-nullish-coalescing
  const rawColor = event.subject_color || event.category_color;

  // Ensure valid hex color for MUI's getContrastText
  const bgColor =
    rawColor && /^#[0-9a-fA-F]{3,8}$/.test(rawColor)
      ? rawColor
      : theme.palette.primary.main;
  const textColor = theme.palette.getContrastText(bgColor);

  const heightInEm = containerSize.height / fontSize;
  const content =
    heightInEm < EVENT_SIZE_THRESHOLDS.H_SMALL ? (
      <SmallEvent event={event} isStudent={isHanich} />
    ) : heightInEm < EVENT_SIZE_THRESHOLDS.H_MEDIUM ? (
      <MediumEvent event={event} isStudent={isHanich} />
    ) : (
      <LargeEvent event={event} isStudent={isHanich} />
    );

  const tooltipTitle = [
    buildEventName(event, isHanich),
    event.subject_symbol,
    event.room_name,
    ...event.attendee_names,
  ]
    .filter(Boolean)
    .join(" - ");

  return (
    <Tooltip title={tooltipTitle} placement="top">
      <Box
        ref={ref}
        dir="rtl"
        onMouseDownCapture={preventDrag}
        sx={{
          p: 0.2,
          bgcolor: bgColor,
          color: textColor,
          transition: theme.transitions.create(["background-color", "transform"]),
          "&:hover": {
            bgcolor: alpha(bgColor, 0.85),
          },
          height: "100%",
          boxSizing: "border-box",
          borderRadius: "4px",
          overflow: "hidden",
        }}
      >
        {content}
      </Box>
    </Tooltip>
  );
};
