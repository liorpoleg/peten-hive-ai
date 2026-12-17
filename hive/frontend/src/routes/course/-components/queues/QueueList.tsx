import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import { useQueuesListSuspense } from "src/backend/api/core";
import { CourseUser } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { QueueCreate } from "src/backend/forms/Queue";
import { Boundary } from "src/components/Boundary";
import { ErrorPrompt } from "src/components/MessagePrompt";
import { TitleStack } from "src/components/TitleStack";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { Queue } from "./Queue";

const QueueListContent = ({
  module,
  user,
}: {
  module?: number;
  user?: CourseUser;
}) => {
  const { data: queues } = useQueuesListSuspense({
    ...(module ? { module } : user ? { user: user.id } : {}),
  });

  return queues.length == 0 ? (
    <Typography
      variant="caption"
      sx={{
        opacity: 0.5,
        width: "100%",
        display: "block",
        my: 2,
        ml: "5px",
      }}
    >
      No queues yet.
    </Typography>
  ) : (
    queues
      .sort((a, b) => b.id - a.id)
      .map((queue) => (
        <Box key={queue.id}>
          <Boundary>
            <Queue id={queue.id} user={user} />
          </Boundary>
        </Box>
      ))
  );
};

export const QueueList = ({
  module,
  user,
}: {
  module?: number;
  user?: CourseUser;
}) => {
  const [errorMessage, setErrorMessage] = useState("");
  const { isSegel } = useImmutableUserData();
  return (
    <>
      <TitleStack>
        <Typography variant="h4">Queues</Typography>
        {isSegel && (
          <ObjectButton edit={false} icon name="Queue">
            {(closeCallback) => (
              <QueueCreate
                module={module}
                user={user ? user.id : undefined}
                onCreate={closeCallback}
                onCancel={closeCallback}
              />
            )}
          </ObjectButton>
        )}
      </TitleStack>
      <Boundary>
        <QueueListContent module={module} user={user} />
      </Boundary>
      <ErrorPrompt
        message={errorMessage}
        onClose={() => {
          setErrorMessage("");
        }}
      />
    </>
  );
};
