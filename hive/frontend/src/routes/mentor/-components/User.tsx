import { useDraggable } from "@dnd-kit/core";
import { CSS } from "@dnd-kit/utilities";
import MonitorIcon from "@mui/icons-material/Monitor";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Paper from "@mui/material/Paper";
import { useTheme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import { useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import {
  useManagementUsersListSuspense,
  useManagementUsersPartialUpdate,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { CourseUser, Seating, StatusEnum } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { SeatingEdit } from "src/backend/forms/Seating";
import { UserMentorEdit } from "src/backend/forms/UserMentor";
import { CardAvatar } from "src/components/Avatar";
import { Boundary } from "src/components/Boundary";
import { ClosableDialog } from "src/components/ClosableDialog";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { StatusBadge } from "src/routes/mentor/-components/StatusBadge";

export const MentorUser = ({
  student,
  onDialogStateChange,
}: {
  student: CourseUser;
  onDialogStateChange?: (isOpen: boolean) => void;
}) => {
  const mutation = useManagementUsersPartialUpdate();
  const queryClient = useQueryClient();
  const { id: currentUserId } = useImmutableUserData();

  const sendToToilet = () => {
    mutation.mutate(
      { id: student.id, data: { status: StatusEnum.Toilet } },
      {
        onSuccess: () => {
          queryClient.invalidateQueries({
            queryKey: ["api", "core", "management", "users"],
          });
        },
      },
    );
  };

  const [isEditing, setIsEditing] = useState(false);
  const setIsEditingWrapper = (newValue: boolean) => {
    setIsEditing(newValue);
    onDialogStateChange?.(newValue);
  };

  const theme = useTheme();
  const [timer, setTimer] = useState<NodeJS.Timeout | null>(null);

  return (
    <>
      <StatusBadge
        status={student.status}
        time={student.status_date}
        onClick={(event) => {
          if (student.status == StatusEnum.Toilet_Request && event.detail > 1) {
            sendToToilet();
            if (timer) {
              clearTimeout(timer);
              setTimer(null);
            }
          } else {
            setTimer(
              setTimeout(() => {
                setIsEditingWrapper(true);
              }, 200),
            );
          }
        }}
      >
        <Tooltip
          placement="top"
          title={
            <Box
              sx={{ display: "flex", flexDirection: "column", alignItems: "center" }}
            >
              <Box>{student.display_name}</Box>
              {student.hostname && <Box> Hostname: {student.hostname}</Box>}
            </Box>
          }
        >
          <div>
            <CardAvatar
              user={student}
              border={
                student.mentor == currentUserId ? theme.palette.secondary.main : ""
              }
            />
            <Box
              sx={{
                justifyContent: "center",
                textAlign: "left",
                fontSize: 10,
                color:
                  student.mentor == currentUserId
                    ? theme.palette.secondary.main
                    : "",
                overflow: "hidden",
                textOverflow: "ellipsis",
                width: 56,
                paddingLeft: 0.1,
                paddingRight: 0.1,
                height: 31,
              }}
            >
              {student.display_name}
            </Box>
          </div>
        </Tooltip>
      </StatusBadge>
      <ClosableDialog
        name={`Mentor ${student.display_name}`}
        open={isEditing}
        onClose={() => {
          setIsEditingWrapper(false);
        }}
        minWidth={75}
      >
        <Boundary skeleton>
          <UserMentorEdit
            id={student.id}
            onDestroy={() => {
              setIsEditingWrapper(false);
            }}
            onCancel={() => {
              setIsEditingWrapper(false);
            }}
            onUpdate={() => {
              setIsEditingWrapper(false);
            }}
          />
        </Boundary>
      </ClosableDialog>
    </>
  );
};

export const DraggableMentorUser = ({ seat }: { seat: Seating }) => {
  const { attributes, listeners, setNodeRef, transform } = useDraggable({
    id: seat.id,
  });

  const [seatDialogOpen, setSeatDialogOpen] = useState(false);
  const [userDialogOpen, setUserDialogOpen] = useState(false);
  const dialogOpen = seatDialogOpen || userDialogOpen;
  const activeAttributes = dialogOpen ? {} : attributes;
  const activeListeners = dialogOpen ? {} : listeners;

  const { data: students } = useManagementUsersListSuspense(
    {
      clearance__in: [Clearance.Hanich],
      classes__id__in: [seat.classroom],
    },
    {
      query: {
        refetchInterval: 5000,
      },
    },
  );

  const student = useMemo(
    () => students.find((s) => s.id == seat.hanich),
    [seat.hanich, students],
  );

  const style = {
    position: "absolute" as const,
    transform: dialogOpen ? undefined : CSS.Translate.toString(transform),
    top: seat.y,
    left: seat.x,
  };

  return (
    <div
      id={seat.id.toString()}
      ref={setNodeRef}
      style={style}
      {...activeAttributes}
      {...activeListeners}
    >
      <Paper
        sx={{
          width: import.meta.env.HIVE_HOST_LINK_FORMAT ? 105 : 90,
          height: 82,
          position: "relative",
          display: "flex",
          justifyContent: "space-evenly",
          alignItems: "center",
        }}
        elevation={10}
      >
        <ObjectButton
          edit
          icon
          color="inherit"
          name={`Hostname: ${seat.hostname ?? "(unknown)"}`}
          size="small"
          sx={{
            flexShrink: 2,
            height: "100%",
            borderTopRightRadius: 0,
            borderBottomRightRadius: 0,
            borderTopLeftRadius: 4,
            borderBottomLeftRadius: 4,
            "& .MuiSvgIcon-root": { fontSize: "0.5em" },
            mr: 0.1,
            bgcolor: "rgba(0,0,0,0.3)",
            color: "rgba(255,255,255,0.5)",
            p: 0,
          }}
          onDialogStateChange={setSeatDialogOpen}
        >
          {(closeCallback) => (
            <SeatingEdit
              id={seat.id}
              onUpdate={closeCallback}
              onDestroy={closeCallback}
              onCancel={closeCallback}
            />
          )}
        </ObjectButton>
        <Box sx={{ flexGrow: 2, display: "flex", justifyContent: "center" }}>
          {student ? (
            <MentorUser student={student} onDialogStateChange={setUserDialogOpen} />
          ) : (
            <Tooltip title="Nobody's Here...">
              <Avatar sx={{ opacity: 0.5 }} />
            </Tooltip>
          )}
        </Box>
        {import.meta.env.HIVE_HOST_LINK_FORMAT && (
          <Tooltip title={seat.hostname ? `Go to host ${seat.hostname}` : ""}>
            <IconButton
              size="small"
              disabled={!seat.hostname}
              sx={{
                color: "rgba(0,0,0,0.8)",
                "&.Mui-disabled": { color: "rgba(0,0,0,0.2)" },
                mr: 0.2,
              }}
              component="a"
              href={import.meta.env.HIVE_HOST_LINK_FORMAT.replace(
                "<<HOST>>",
                seat.hostname ?? "",
              )}
              target="_blank"
              rel="noopener noreferrer"
            >
              <MonitorIcon
                sx={{
                  fontSize: "1em",
                }}
              />
            </IconButton>
          </Tooltip>
        )}
      </Paper>
    </div>
  );
};
