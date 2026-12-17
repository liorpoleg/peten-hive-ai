/**
 * Main schedule page.
 * Renders the React Big Calendar with event editing dialog.
 */
import CalendarMonth from "@mui/icons-material/CalendarMonth";
import CastIcon from "@mui/icons-material/Cast";
import FormatTextdirectionLToRIcon from "@mui/icons-material/FormatTextdirectionLToR";
import FormatTextdirectionRToLIcon from "@mui/icons-material/FormatTextdirectionRToL";
import NavigateBeforeIcon from "@mui/icons-material/NavigateBefore";
import NavigateNextIcon from "@mui/icons-material/NavigateNext";
import TodayIcon from "@mui/icons-material/Today";
import ZoomInIcon from "@mui/icons-material/ZoomIn";
import ZoomOutIcon from "@mui/icons-material/ZoomOut";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import ButtonGroup from "@mui/material/ButtonGroup";
import Dialog from "@mui/material/Dialog";
import BaseIconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { type DateView } from "@mui/x-date-pickers";
import { DateCalendar } from "@mui/x-date-pickers/DateCalendar";
import { type PickerSelectionState } from "@mui/x-date-pickers/internals";
import { createLazyFileRoute, useNavigate } from "@tanstack/react-router";
import {
  addDays,
  addWeeks,
  startOfWeek,
  endOfWeek,
  format,
  startOfDay,
} from "date-fns";
import { useCallback, useMemo, useState } from "react";
import { View } from "react-big-calendar";

import { ClosableDialog, FramerFade } from "src/components/ClosableDialog";
import { EventCreate, EventEdit } from "src/powersync/forms/Event";
import { usePowerSyncStatus } from "src/powersync/hooks";
import {
  useAllUserData,
  useImmutableUserData,
} from "src/routes/login/-components/hooks";
import { Route as ScheduleRoute } from "src/routes/schedule";
import { formatDateForQueryString } from "src/utils/formatDate";

import { HiveCalendar } from "./-components/calendar/Calendar";
import { useCalendarActions } from "./-components/calendar/useCalendarActions";
import { useCalendarEvents } from "./-components/calendar/useCalendarEvents";
import { DailyReview } from "./-components/DailyReview";
import { ManageCategories } from "./-components/ManageCategories";

import type { CalendarEvent } from "./-components/calendar/types";

const isInternalSchedule = import.meta.env.HIVE_SCHEDULE_MODE === "internal";

export const CalendarPage = () => {
  const theme = useTheme();
  const { isSegel, teacher } = useImmutableUserData();
  const { only_today } = useAllUserData("only_today");
  const canEdit = isSegel && isInternalSchedule;
  const hideNav = only_today && !isSegel;
  const { events } = useCalendarEvents();

  const { date: dateString } = ScheduleRoute.useSearch();
  const navigate = useNavigate({ from: ScheduleRoute.fullPath });
  const currentDate = useMemo(
    () => (dateString ? new Date(dateString) : startOfDay(new Date())),
    [dateString],
  );
  const [datePickerOpen, setDatePickerOpen] = useState(false);
  const [currentView, setCurrentView] = useState<View>("day");
  const [zoomedIn, setZoomedIn] = useState(false);
  const [rtl, setRtl] = useState(false);

  const setCurrentDate = useCallback(
    (dateOrUpdater: Date | ((prev: Date) => Date)) => {
      const newDate =
        typeof dateOrUpdater === "function"
          ? dateOrUpdater(currentDate)
          : dateOrUpdater;
      navigate({
        search: { date: formatDateForQueryString(newDate) },
        replace: true,
        resetScroll: false,
      });
    },
    [currentDate, navigate],
  );

  const weekStart = useMemo(
    () => startOfWeek(currentDate, { weekStartsOn: 0 }),
    [currentDate],
  );
  const weekEnd = useMemo(
    () => endOfWeek(currentDate, { weekStartsOn: 0 }),
    [currentDate],
  );
  const title = useMemo(() => {
    if (currentView === "day") return format(currentDate, "EEEE, MMM d, yyyy");
    // Work week: Sun–Thu (Israeli work week), full week: Sun–Sat
    const end = currentView === "work_week" ? addDays(weekEnd, -2) : weekEnd;
    return `${format(weekStart, "MMM d")} – ${format(end, "MMM d, yyyy")}`;
  }, [currentView, currentDate, weekStart, weekEnd]);
  const { moveEvent } = useCalendarActions();
  const status = usePowerSyncStatus();

  // Optimistic updates: immediately reflect drag/resize changes so the
  // calendar doesn't blink back to the old position while waiting for the
  // watched query to pick up the SQLite write.
  const [optimisticUpdates, setOptimisticUpdates] = useState<
    Map<string, { start: Date; end: Date; room_id?: string | null }>
  >(new Map());

  const displayEvents = useMemo(() => {
    if (optimisticUpdates.size === 0) return events;
    // Return original events reference when all overrides match the watched
    // query data (i.e. SQLite caught up). Avoids creating new object
    // identities that would cause react-big-calendar to re-render components.
    const mapped = events.map((e) => {
      const update = optimisticUpdates.get(e.id);
      if (!update) return e;
      if (
        e.start.getTime() === update.start.getTime() &&
        e.end.getTime() === update.end.getTime()
      )
        return e;
      return {
        ...e,
        start: update.start,
        end: update.end,
        ...(update.room_id !== undefined ? { room_id: update.room_id } : {}),
      };
    });
    return mapped.every((e, i) => e === events[i]) ? events : mapped;
  }, [events, optimisticUpdates]);

  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingEvent, setEditingEvent] = useState<CalendarEvent | null>(null);
  const [createDefaults, setCreateDefaults] =
    useState<Partial<CalendarEvent> | null>(null);

  const closeDialog = useCallback(() => {
    setDialogOpen(false);
    setEditingEvent(null);
    setCreateDefaults(null);
  }, []);

  const handleSaveEvent = useCallback(
    async (event: CalendarEvent) => {
      setOptimisticUpdates((prev) => {
        const next = new Map(prev);
        next.set(event.id, {
          start: event.start,
          end: event.end,
          room_id: event.room_id,
        });
        return next;
      });
      await moveEvent(event.id, event.start, event.end, event.room_id);
    },
    [moveEvent],
  );

  const handleEditEvent = useCallback((event: CalendarEvent) => {
    setEditingEvent(event);
    setCreateDefaults(null);
    setDialogOpen(true);
  }, []);

  const handleCreateEvent = useCallback((partial: Partial<CalendarEvent>) => {
    setEditingEvent(null);
    setCreateDefaults(partial);
    setDialogOpen(true);
  }, []);

  const uploadError = status.dataFlowStatus.uploadError;

  return (
    <Stack
      sx={{
        mx: -5,
        mt: -3,
        mb: -3,
        height: `calc(100vh - ${String(theme.navBarHeight)}px)`,
        overflow: "hidden",
      }}
    >
      {uploadError && (
        <Alert severity="error" sx={{ whiteSpace: "pre-wrap", mx: 5 }}>
          Sync error:{" "}
          {uploadError instanceof Error
            ? uploadError.message
            : JSON.stringify(uploadError)}
        </Alert>
      )}

      <Stack sx={{ px: 2, py: 0.5 }} direction="row" alignItems="center">
        <Stack direction="row" alignItems="center" sx={{ flex: 1 }}>
          {!hideNav && (
            <ButtonGroup size="small">
              <Button
                onClick={() => {
                  setCurrentView("day");
                }}
              >
                Day
              </Button>
              <Button
                onClick={() => {
                  setCurrentView("work_week");
                }}
              >
                Work Week
              </Button>
              <Button
                onClick={() => {
                  setCurrentView("week");
                }}
              >
                Week
              </Button>
            </ButtonGroup>
          )}
          {teacher && (
            <Tooltip title="Kiosk Mode">
              <BaseIconButton
                onClick={() => {
                  window.open("/schedule/kiosk", "_blank");
                }}
              >
                <CastIcon />
              </BaseIconButton>
            </Tooltip>
          )}
        </Stack>

        <Stack direction="row" alignItems="center" spacing={1}>
          <Typography variant="h6">{title}</Typography>
          {isSegel && <DailyReview date={currentDate.toISOString()} />}
          {isSegel && <ManageCategories />}
        </Stack>

        <Stack
          direction="row"
          alignItems="center"
          justifyContent="flex-end"
          spacing={0.5}
          sx={{ flex: 1 }}
        >
          <Tooltip title={rtl ? "Left to Right" : "Right to Left"}>
            <BaseIconButton
              onClick={() => {
                setRtl((prev) => !prev);
              }}
            >
              {rtl ? (
                <FormatTextdirectionLToRIcon />
              ) : (
                <FormatTextdirectionRToLIcon />
              )}
            </BaseIconButton>
          </Tooltip>
          <Tooltip title={zoomedIn ? "Zoom out" : "Zoom In"}>
            <BaseIconButton
              onClick={() => {
                setZoomedIn((prev) => !prev);
              }}
            >
              {zoomedIn ? <ZoomOutIcon /> : <ZoomInIcon />}
            </BaseIconButton>
          </Tooltip>
          {!hideNav && (
            <>
              <Tooltip title="Today">
                <BaseIconButton
                  onClick={() => {
                    setCurrentDate(new Date());
                  }}
                >
                  <TodayIcon sx={{ transform: "translateY(1px)" }} />
                </BaseIconButton>
              </Tooltip>
              <Tooltip title="Pick Date">
                <BaseIconButton
                  onClick={() => {
                    setDatePickerOpen(true);
                  }}
                >
                  <CalendarMonth />
                </BaseIconButton>
              </Tooltip>
              <Tooltip
                title={currentView === "day" ? "Previous Day" : "Previous Week"}
              >
                <BaseIconButton
                  onClick={() => {
                    setCurrentDate((d) =>
                      currentView === "day" ? addDays(d, -1) : addWeeks(d, -1),
                    );
                  }}
                >
                  <NavigateBeforeIcon />
                </BaseIconButton>
              </Tooltip>
              <Tooltip title={currentView === "day" ? "Next Day" : "Next Week"}>
                <BaseIconButton
                  onClick={() => {
                    setCurrentDate((d) =>
                      currentView === "day" ? addDays(d, 1) : addWeeks(d, 1),
                    );
                  }}
                >
                  <NavigateNextIcon />
                </BaseIconButton>
              </Tooltip>
            </>
          )}
        </Stack>
      </Stack>

      <Box sx={{ flex: 1, minHeight: 0 }}>
        <HiveCalendar
          events={displayEvents}
          date={currentDate}
          view={currentView}
          height="100%"
          onNavigate={(newDate) => {
            setCurrentDate(newDate);
          }}
          editing={
            canEdit
              ? {
                  onSaveEvent: handleSaveEvent,
                  onEditEvent: handleEditEvent,
                  onCreateEvent: handleCreateEvent,
                }
              : undefined
          }
          zoomedIn={zoomedIn}
          rtl={rtl}
        />
      </Box>

      <Dialog
        onClose={() => {
          setDatePickerOpen(false);
        }}
        open={datePickerOpen}
        slots={{
          transition: FramerFade,
        }}
      >
        <DateCalendar
          value={currentDate}
          views={["year", "month", "day"]}
          onChange={(
            newDate: Date | null,
            selectionState?: PickerSelectionState,
            selectedView?: DateView,
          ) => {
            if (selectionState === "finish" && selectedView !== undefined) {
              setCurrentDate(newDate ?? new Date());
              setDatePickerOpen(false);
            }
          }}
        />
      </Dialog>

      <ClosableDialog
        name={editingEvent ? "Edit Event" : "Create Event"}
        open={dialogOpen}
        onClose={closeDialog}
      >
        {editingEvent ? (
          <EventEdit
            event={editingEvent}
            onUpdate={closeDialog}
            onDestroy={closeDialog}
            onCancel={closeDialog}
          />
        ) : (
          <EventCreate
            defaults={createDefaults ?? undefined}
            onCreate={closeDialog}
            onCancel={closeDialog}
          />
        )}
      </ClosableDialog>
    </Stack>
  );
};

export const Route = createLazyFileRoute("/schedule/")({
  component: CalendarPage,
});
