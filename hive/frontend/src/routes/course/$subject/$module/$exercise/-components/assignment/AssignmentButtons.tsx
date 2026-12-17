import FlagIcon from "@mui/icons-material/Flag";
import NotificationImportantIcon from "@mui/icons-material/NotificationImportant";
import NotificationsActiveIcon from "@mui/icons-material/NotificationsActive";
import NotificationsOffIcon from "@mui/icons-material/NotificationsOff";
import TimerIcon from "@mui/icons-material/Timer";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import { useQueryClient } from "@tanstack/react-query";

import {
  useAssignmentsPartialUpdate,
  useAssignmentsRetrieveSuspense,
  useAssignmentsSubscribeUpdate,
  useAssignmentsUnsubscribeUpdate,
} from "src/backend/api/core";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { AssignmentEdit } from "src/backend/forms/Assignment";
import { AssignmentTimerEdit } from "src/backend/forms/AssignmentTimer";
import { NotificationCreate } from "src/backend/forms/Notification";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const AssignmentButtons = ({
  assignmentId,
  onDestroy,
}: {
  assignmentId: number;
  onDestroy: () => void;
}) => {
  const { isSegel, isChecker } = useImmutableUserData();

  const { data: assignment } = useAssignmentsRetrieveSuspense(assignmentId, {
    query: { refetchInterval: 10000 },
  });

  const subscriptionMutation = useAssignmentsSubscribeUpdate();
  const unsubscribeMutation = useAssignmentsUnsubscribeUpdate();
  const flagMutation = useAssignmentsPartialUpdate();

  const queryClient = useQueryClient();

  const update = () => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "assignments"],
    });
  };

  const toggleSubscription = () => {
    const mutation = assignment.is_subscribed
      ? unsubscribeMutation
      : subscriptionMutation;
    mutation.mutate({ id: assignment.id }, { onSuccess: update });
  };

  const toggleFlag = () => {
    flagMutation.mutate(
      { id: assignment.id, data: { flagged: !assignment.flagged } },
      { onSuccess: update },
    );
  };

  return (
    <>
      {isSegel && (
        <>
          <ObjectButton edit icon name="Assignment">
            {(closeCallback) => (
              <AssignmentEdit
                id={assignment.id}
                onDestroy={onDestroy}
                onCancel={closeCallback}
                onUpdate={closeCallback}
              />
            )}
          </ObjectButton>

          <ObjectButton
            edit
            icon
            name="Timer"
            customTitle="Assignment Timer"
            customIcon={
              assignment.timer ? (
                <TimerIcon color="primary" />
              ) : (
                <TimerIcon color="disabled" />
              )
            }
          >
            {(closeCallback) => (
              <AssignmentTimerEdit
                id={assignment.id}
                onUpdate={closeCallback}
                onCancel={closeCallback}
              />
            )}
          </ObjectButton>
        </>
      )}
      {isChecker && (
        <>
          <Tooltip
            title={
              assignment.is_subscribed
                ? "Subscribed to notifications, click to unsubscribe"
                : "Click to subscribe to notifications"
            }
          >
            <IconButton onClick={toggleSubscription} color="primary">
              {assignment.is_subscribed ? (
                <NotificationsActiveIcon color="primary" />
              ) : (
                <NotificationsOffIcon color="disabled" />
              )}
            </IconButton>
          </Tooltip>
          <ObjectButton
            edit={false}
            icon
            name="Alert"
            customTitle="Alert Staff Member"
            customIcon={<NotificationImportantIcon />}
          >
            {(closeCallback) => (
              <NotificationCreate
                assignment={assignment.id}
                help={undefined}
                onCreate={closeCallback}
                onCancel={closeCallback}
                extra={{ user: assignment.user }}
              />
            )}
          </ObjectButton>
          <Tooltip
            title={
              assignment.flagged
                ? "Click to unflag assignment"
                : "Click to flag assignment"
            }
          >
            <IconButton onClick={toggleFlag}>
              <FlagIcon color={assignment.flagged ? "error" : "disabled"} />
            </IconButton>
          </Tooltip>
        </>
      )}
    </>
  );
};
