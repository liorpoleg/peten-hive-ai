import Grid from "@mui/material/Grid";
import Typography from "@mui/material/Typography";
import { createLazyFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";

import {
  useManagementUsersListSuspense,
  useQueuesListSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { HelpTypeEnum } from "src/backend/api/core.schemas";
import { Boundary } from "src/components/Boundary";
import { ChatList } from "src/routes/(help)/chat/-components/ChatList";
import { HelpList } from "src/routes/(help)/help/-components/HelpList";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { MentorNotifications } from "src/routes/mentor/-components/MentorNotifications";
import { MentorUser } from "src/routes/mentor/-components/User";
import { getTitle } from "src/utils/getTitle";

import { UserQueueMatrixes } from "./-components/UserQueueMatrixes";

const Mentor = () => {
  const { id } = useImmutableUserData();

  useEffect(() => {
    document.title = getTitle("Mentees");
  }, []);

  const { data: students } = useManagementUsersListSuspense(
    { mentor__id: id, clearance__in: [Clearance.Hanich] },
    { query: { refetchInterval: 5000 } },
  );

  const { data: queues } = useQueuesListSuspense(
    { mentor__id: id },
    { query: { refetchInterval: 5000 } },
  );

  return (
    <>
      <Typography variant="h3" sx={{ mb: 2 }}>
        Mentees
      </Typography>
      {students.length == 0 ? (
        <Typography
          variant="caption"
          sx={{
            opacity: 0.5,
            width: "100%",
            display: "block",
            mt: 2,
            ml: "5px",
          }}
        >
          You don&apos;t yet have any mentees.
        </Typography>
      ) : (
        <>
          <Typography variant="h4" sx={{ mb: 2 }}>
            Students
          </Typography>
          <Boundary>
            <MentorNotifications key={id} mentor={id} />
          </Boundary>
          <Grid container spacing={2}>
            <Grid size={12} container spacing={7} sx={{ mb: 1 }}>
              {students.map((s) => (
                <Grid key={s.id}>
                  <MentorUser student={s} />
                </Grid>
              ))}
            </Grid>
            <Grid size={12}>
              <HelpList
                mentor={[id]}
                rows={1}
                initialOrder="last_response"
                current
                type={[HelpTypeEnum.Exercise]}
                expandedByDefault
                alwaysExpanded
              />
            </Grid>
            <Grid size={12}>
              <ChatList mentor={[id]} rows={1} />
            </Grid>
            <Grid size={12}>
              <UserQueueMatrixes queues={queues} users={students} />
            </Grid>
          </Grid>
        </>
      )}
    </>
  );
};

export const Route = createLazyFileRoute("/mentor/mentees")({
  component: Mentor,
});
