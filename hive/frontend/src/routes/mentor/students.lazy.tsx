import EditIcon from "@mui/icons-material/Edit";
import PersonAddIcon from "@mui/icons-material/PersonAddAlt1";
import Collapse from "@mui/material/Collapse";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import Paper from "@mui/material/Paper";
import { useTheme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { createLazyFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";

import {
  useCourseSubjectsListSuspense,
  useManagementUsersListSuspense,
  useQueuesRetrieveSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { CourseUser } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { UserCreate, UserEdit } from "src/backend/forms/User";
import { UserMentorEdit } from "src/backend/forms/UserMentor";
import { BlankAvatar, CardAvatar } from "src/components/Avatar";
import { Boundary } from "src/components/Boundary";
import { ExpandIcon } from "src/components/ExpandIcon";
import { UserFilter } from "src/filters/UserFilter";
import { ChatList } from "src/routes/(help)/chat/-components/ChatList";
import { HelpList } from "src/routes/(help)/help/-components/HelpList";
import { QueueList } from "src/routes/course/-components/queues/QueueList";
import { QueueMatrix } from "src/routes/course/-components/queues/QueueMatrix";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { MentorNotifications } from "src/routes/mentor/-components/MentorNotifications";
import { UserMatrix } from "src/routes/mentor/-components/UserMatrix";
import { getTitle } from "src/utils/getTitle";

import { StatusBadge } from "./-components/StatusBadge";

const UserQueueMatrix = ({
  queueId,
  currentUserObject,
}: {
  queueId: number;
  currentUserObject: CourseUser;
}) => {
  const { data: queue } = useQueuesRetrieveSuspense(queueId);
  return (
    <QueueMatrix users={[currentUserObject]} queue={queue} hideUser notOrientable />
  );
};

const UserMentor = ({ currentUserObject }: { currentUserObject: CourseUser }) => {
  const { data: subjects } = useCourseSubjectsListSuspense();

  const [expanded, setExpanded] = useState(true);

  return (
    <>
      <Boundary>
        <MentorNotifications
          key={currentUserObject.id}
          user={currentUserObject.id}
        />
      </Boundary>
      <Grid size={12}>
        <Typography variant="h4" sx={{ mt: 3, mb: 2 }}>
          Mentor
          <Tooltip title={expanded ? "Collapse" : "Expand"}>
            <IconButton
              onClick={() => {
                setExpanded(!expanded);
              }}
            >
              <ExpandIcon expanded={expanded} />
            </IconButton>
          </Tooltip>
        </Typography>
        <Collapse in={expanded}>
          <Paper sx={{ width: "100%", p: 2, mb: 1 }}>
            <UserMentorEdit id={currentUserObject.id} />
          </Paper>
        </Collapse>
      </Grid>
      <Grid size={12} sx={{ opacity: currentUserObject.override_queue ? 0.5 : 1 }}>
        <Typography variant="h4" sx={{ mb: 2 }}>
          Current Class Queue
        </Typography>
        <Boundary>
          {currentUserObject.queue ? (
            <UserQueueMatrix
              queueId={currentUserObject.queue}
              currentUserObject={currentUserObject}
            />
          ) : (
            <i>(None)</i>
          )}
        </Boundary>
        <Typography variant="h4" sx={{ mb: 2, mt: 4 }}>
          Current User Queue
        </Typography>
        <Boundary>
          {currentUserObject.user_queue ? (
            <UserQueueMatrix
              queueId={currentUserObject.user_queue}
              currentUserObject={currentUserObject}
            />
          ) : (
            <i>(None)</i>
          )}
        </Boundary>
      </Grid>
      <Grid size={12}>
        <Typography variant="h4" sx={{ mb: 2 }}>
          Current Override Queue
        </Typography>
        <Boundary>
          {currentUserObject.override_queue ? (
            <UserQueueMatrix
              queueId={currentUserObject.override_queue}
              currentUserObject={currentUserObject}
            />
          ) : (
            <i>(None)</i>
          )}
        </Boundary>
      </Grid>
      <Grid size={12}>
        <QueueList user={currentUserObject} />
      </Grid>
      <Grid size={12}>
        <HelpList
          user={[currentUserObject.id]}
          rows={1}
          expandedByDefault
          alwaysExpanded
        />
      </Grid>
      <Grid size={12}>
        <ChatList user={[currentUserObject.id]} rows={1} />
      </Grid>
      {
        <Grid size={12}>
          <Typography variant="h4" sx={{ mb: 2 }}>
            Assignments
          </Typography>
          {subjects.map((subject) => (
            <UserMatrix
              subject={subject}
              user={currentUserObject}
              key={subject.id}
            />
          ))}
        </Grid>
      }
    </>
  );
};
export const Students = () => {
  const { id: requestedStudentId } = Route.useSearch();

  const { isAdmin, id: myUserId } = useImmutableUserData();

  const theme = useTheme();

  const navigate = useNavigate();

  const { data: users } = useManagementUsersListSuspense(
    {
      clearance__in: [Clearance.Hanich],
    },
    { query: { refetchInterval: 5000 } },
  );

  const requestedStudent = useMemo(
    () => users.find((user) => user.id == requestedStudentId),
    [requestedStudentId, users],
  );

  const [newStudent, setNewStudent] = useState<null | number>(null);

  useEffect(() => {
    if (newStudent && users.find((c) => c.id == newStudent)) {
      setNewStudent(null);
      navigate({ to: "/mentor/students", search: { id: newStudent } });
    }
  }, [requestedStudentId, requestedStudent, navigate, newStudent, users]);

  useEffect(() => {
    if (requestedStudent) {
      document.title = getTitle(requestedStudent.display_name);
    } else {
      document.title = getTitle("Students");
    }
  }, [requestedStudent]);

  return (
    <>
      <Grid container spacing={2}>
        <Grid container spacing={8} size={{ xs: 12, md: "grow" }}>
          <Grid size="auto">
            {requestedStudent ? (
              <StatusBadge
                status={requestedStudent.status}
                time={requestedStudent.status_date}
              >
                <CardAvatar
                  user={requestedStudent}
                  border={
                    requestedStudent.mentor == myUserId
                      ? theme.palette.secondary.main
                      : ""
                  }
                />
              </StatusBadge>
            ) : (
              <BlankAvatar />
            )}
          </Grid>
          <Grid size="grow">
            <UserFilter
              value={requestedStudent ?? null}
              setValue={(value) =>
                value
                  ? navigate({
                      to: "/mentor/students",
                      search: { id: value.id },
                    })
                  : navigate({ to: "/mentor/students" })
              }
              users={users}
            />
          </Grid>
        </Grid>

        <Grid size={{ xs: isAdmin ? 6 : 12, md: 1 }}>
          <ObjectButton
            edit
            icon={false}
            disabled={!requestedStudent}
            name="Student"
            sx={{ width: "100%", height: "100%" }}
            customIcon={<EditIcon />}
          >
            {(closeCallback) =>
              requestedStudent && (
                <UserEdit
                  id={requestedStudent.id}
                  onUpdate={closeCallback}
                  onDestroy={closeCallback}
                  onCancel={closeCallback}
                />
              )
            }
          </ObjectButton>
        </Grid>

        {isAdmin && (
          <Grid size={{ xs: 6, md: 1 }}>
            <ObjectButton
              edit={false}
              icon={false}
              name="Student"
              sx={{ width: "100%", height: "100%" }}
              customIcon={<PersonAddIcon />}
            >
              {(closeCallback) => (
                <UserCreate
                  hanich
                  onCreate={(object) => {
                    closeCallback();
                    setNewStudent(object.id);
                  }}
                  onCancel={closeCallback}
                />
              )}
            </ObjectButton>
          </Grid>
        )}
      </Grid>
      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Boundary>
          {requestedStudent && <UserMentor currentUserObject={requestedStudent} />}
        </Boundary>
      </Grid>
    </>
  );
};

export const Route = createLazyFileRoute("/mentor/students")({
  component: Students,
});
