import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import { CourseUser, Queue } from "src/backend/api/core.schemas";
import { ExpandIcon } from "src/components/ExpandIcon";
import { TitleStack } from "src/components/TitleStack";
import { QueueMatrix } from "src/routes/course/-components/queues/QueueMatrix";

enum UserQueueField {
  Override = "override_queue",
  Class = "queue",
  User = "user_queue",
}

const UserQueueTypes = [
  { title: "Override", field: UserQueueField.Override, expandedDefault: true },
  { title: "Class", field: UserQueueField.Class, expandedDefault: true },
  { title: "User", field: UserQueueField.User, expandedDefault: false },
];

const TypeQueueMatrixes = ({
  users,
  queues,
  field,
  title,
  expandedDefault,
}: {
  users: CourseUser[];
  queues: Queue[];
  field: UserQueueField;
  title: string;
  expandedDefault: boolean;
}) => {
  const [expanded, setExpanded] = useState(expandedDefault);

  const queueUsers = queues
    .map((queue) => ({
      queue,
      users: users.filter((student) => student[field] == queue.id),
    }))
    .filter(({ users }) => users.length > 0);

  return (
    <>
      <Grid size={12}>
        <TitleStack>
          <Typography variant="h4">{title} Queues</Typography>
          {queueUsers.length > 0 && (
            <Tooltip title={expanded ? "Collapse All" : "Expand All"}>
              <IconButton
                onClick={() => {
                  setExpanded(!expanded);
                }}
              >
                <ExpandIcon expanded={expanded} double />
              </IconButton>
            </Tooltip>
          )}
        </TitleStack>
      </Grid>
      {queueUsers.length > 0 ? (
        queueUsers.map(({ queue, users }) => (
          <Grid size={12} key={queue.id}>
            {users.length > 0 && (
              <QueueMatrix
                users={users}
                queue={queue}
                expandedByDefault={expanded}
                sortable
              />
            )}
          </Grid>
        ))
      ) : (
        <Grid size={12} sx={{ fontStyle: "italic", mt: 3, mb: 2 }}>
          (No students have {title} Queues set)
        </Grid>
      )}
    </>
  );
};

export const UserQueueMatrixes = ({
  users,
  queues,
}: {
  users: CourseUser[];
  queues: Queue[];
}) => (
  <Grid container size={12} spacing={0} sx={{ mt: 2 }}>
    {UserQueueTypes.map(({ title, field, expandedDefault }) => (
      <TypeQueueMatrixes
        key={field}
        title={title}
        field={field}
        users={users}
        queues={queues}
        expandedDefault={expandedDefault}
      />
    ))}
  </Grid>
);
