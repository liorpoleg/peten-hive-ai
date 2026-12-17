import Box from "@mui/material/Box";
import List from "@mui/material/List";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";
import { useRef, useEffect, Fragment } from "react";

import {
  useAssignmentsLockUpdate,
  useAssignmentsUnlockUpdate,
  useAssignmentsResponsesListSuspense,
  useAssignmentsRetrieveSuspense,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import {
  AssignmentResponseEdit,
  AssignmentResponseCreate,
} from "src/backend/forms/AssignmentResponse";
import { Alert } from "src/components/Alert";
import { Boundary } from "src/components/Boundary";
import { Markdown } from "src/components/Markdown";
import { ThreadResponse } from "src/components/ThreadResponse";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { useToggleEditing } from "src/utils/useToggleEditing";

import { AssignmentResponse } from "./AssignmentResponse";

export const Assignment = ({
  assignmentId,
  exerciseId,
}: {
  assignmentId: number;
  exerciseId: number;
}) => {
  const { isChecker, isHanich, id } = useImmutableUserData();

  const lockMutation = useAssignmentsLockUpdate();
  const unlockMutation = useAssignmentsUnlockUpdate();

  const { data: assignment } = useAssignmentsRetrieveSuspense(assignmentId, {
    query: { refetchInterval: 10000 },
  });

  const { data: responses } = useAssignmentsResponsesListSuspense(assignmentId, {
    query: { refetchInterval: 10000 },
  });

  const { data: user } = useManagementUsersRetrieveSuspense(assignment.user);

  const toggleEditing = useToggleEditing(assignment, lockMutation, unlockMutation, [
    "api",
    "core",
    "assignments",
  ]);

  const editable = isHanich || assignment.checker == id;

  const lastResponseRef = useRef<HTMLDivElement>(null);
  const theme = useTheme();

  const scrollToLast = useRef(false);

  useEffect(() => {
    if (isHanich && scrollToLast.current) {
      if (lastResponseRef.current) {
        lastResponseRef.current.scrollIntoView({
          behavior: "smooth",
        });
      }
      scrollToLast.current = false;
    }
  }, [isHanich, responses]);

  return (
    <>
      {assignment.description && <Markdown>{assignment.description}</Markdown>}
      <Boundary ui>
        {assignment.notifications.length > 0 && (
          <List>
            {assignment.notifications.map((n) => (
              <Alert
                notification={n}
                key={n.id}
                queryKey={["api", "core", "assignments"]}
              />
            ))}
          </List>
        )}
      </Boundary>
      <Stack
        sx={{ width: "100%" }}
        spacing={2}
        justifyContent="center"
        direction="column"
      >
        {responses.map((response, index) => (
          <Fragment key={response.id}>
            <Box
              sx={{
                scrollMarginTop: theme.navBarHeight + theme.subjectBarHeight,
                "&&": {
                  mt: 0,
                },
              }}
              ref={index === responses.length - 1 ? lastResponseRef : null}
            />
            <AssignmentResponse
              threadId={assignmentId}
              exerciseId={exerciseId}
              response={response}
              userId={assignment.user}
            >
              {(onClose) => (
                <AssignmentResponseEdit
                  id={response.id}
                  parentId={assignmentId}
                  exerciseId={exerciseId}
                  onCancel={onClose}
                  onUpdate={onClose}
                  gender={user.gender}
                />
              )}
            </AssignmentResponse>
          </Fragment>
        ))}
      </Stack>
      <Box sx={{ m: 4 }} />
      {editable ? (
        <AssignmentResponseCreate
          parentId={assignmentId}
          exerciseId={exerciseId}
          onCreate={() => {
            if (isChecker) {
              toggleEditing();
            } else {
              scrollToLast.current = true;
            }
          }}
          onCancel={isChecker ? toggleEditing : undefined}
          gender={user.gender}
        />
      ) : (
        <ThreadResponse
          checkerId={assignment.checker}
          checkerName={`${assignment.checker_first_name} ${assignment.checker_last_name}`}
          onClick={toggleEditing}
          showPopupOnOverride
        />
      )}
    </>
  );
};
