import AssignmentIcon from "@mui/icons-material/Assignment";
import HelpIcon from "@mui/icons-material/Help";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import { MenuItemProps } from "@mui/material/MenuItem";
import { useQueryClient } from "@tanstack/react-query";
import { MouseEvent } from "react";

import {
  useNotificationDestroy,
  useNotificationPartialUpdate,
} from "src/backend/api/core";
import {
  AssignmentResponseTypeEnum,
  AssignmentStatusEnum,
  HelpResponseTypeEnum,
  HelpStatusEnum,
  HelpTypeEnum,
  Notification as NotificationType,
} from "src/backend/api/core.schemas";
import { MenuItem } from "src/components/Links";
import { HelpStatusIcon } from "src/routes/(help)/-components/HelpStatusIcon";
import { AssignmentStatusIcon } from "src/routes/course/-components/assignments/AssignmentStatusIcon";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

const MouseButton = {
  Left: 0,
  Middle: 1,
  Right: 2,
};

const opensInCurrentTab = (e: MouseEvent<HTMLAnchorElement>) =>
  e.button === MouseButton.Left &&
  !e.ctrlKey &&
  !e.metaKey &&
  !e.shiftKey &&
  !e.altKey;

const NotificationHelpTitle = ({
  notification,
}: {
  notification: NotificationType;
}) => (
  <>
    <b>
      {notification.help_type
        ? notification.help_type == HelpTypeEnum.Chat
          ? "Chat"
          : `${notification.help_type} Help`
        : notification.exercise_name}
    </b>
    {notification.help_title && ` - ${notification.help_title}`}
  </>
);

const NotificationAssignmentTitle = ({
  notification,
}: {
  notification: NotificationType;
}) => <b>{notification.exercise_name}</b>;

const StaffNotification = ({ notification }: { notification: NotificationType }) => {
  const isHelp = !!notification.help;
  const isAssignment = !!notification.assignment;
  return (
    <>
      <ListItemIcon>
        {isHelp && <HelpIcon />}
        {isAssignment && <AssignmentIcon />}
      </ListItemIcon>
      <ListItemText secondary={notification.comment}>
        {notification.for_user_name &&
          `By ${notification.from_user_name} about ${notification.for_user_name}: `}
        {isHelp && <NotificationHelpTitle notification={notification} />}
        {isAssignment && <NotificationAssignmentTitle notification={notification} />}
      </ListItemText>
    </>
  );
};

const ThreadNotification = ({
  notification,
}: {
  notification: NotificationType;
}) => {
  const { isChecker } = useImmutableUserData();

  const isHelp = !!notification.help;
  const isAssignment = !!notification.assignment;
  return (
    <>
      <ListItemIcon>
        {isHelp && (
          <HelpStatusIcon
            status={
              notification.response_type as
                | HelpResponseTypeEnum
                | HelpStatusEnum
                | null
            }
          />
        )}
        {isAssignment && (
          <AssignmentStatusIcon
            status={
              notification.response_type as
                | AssignmentStatusEnum
                | AssignmentResponseTypeEnum
            }
          />
        )}
      </ListItemIcon>
      <ListItemText>
        {isChecker
          ? `${notification.response_type as string} (${notification.for_user_name})`
          : notification.response_type}
        : {isHelp && <NotificationHelpTitle notification={notification} />}
        {isAssignment && <NotificationAssignmentTitle notification={notification} />}
      </ListItemText>
    </>
  );
};

export const SingleNotification = ({
  notification,
  onClose,
  isRead,
  ...props
}: {
  notification: NotificationType;
  onClose: () => void;
  isRead?: boolean;
} & MenuItemProps<"a">) => {
  const queryClient = useQueryClient();
  const destroyMutation = useNotificationDestroy();
  const updateMutation = useNotificationPartialUpdate();

  const update = () => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "notification"],
    });
  };

  const hashtag = notification.for_user ? `#${notification.for_user}` : "";
  const path = notification.help
    ? notification.help_type == HelpTypeEnum.Chat
      ? `/chat/${notification.help}`
      : `/help/${notification.help}`
    : // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
      `/course/${notification.subject!}/${notification.module!}/${notification.exercise!}${hashtag}`;

  const handleClick = (e: MouseEvent<HTMLAnchorElement>) => {
    if (e.button != MouseButton.Left && e.button != MouseButton.Middle) return;

    if (opensInCurrentTab(e)) {
      onClose();
    }

    if (notification.from_user) {
      if (!isRead) {
        updateMutation.mutate(
          { id: notification.id, data: { was_read: true } },
          { onSuccess: update },
        );
      }
    } else {
      destroyMutation.mutate({ id: notification.id }, { onSuccess: update });
    }
  };

  return (
    <MenuItem
      to={path}
      onAuxClick={handleClick}
      onClick={handleClick}
      {...props}
      sx={{
        filter: `brightness(${isRead ? 0.5 : 1})`,
      }}
    >
      {notification.from_user ? (
        <StaffNotification notification={notification} />
      ) : (
        <ThreadNotification notification={notification} />
      )}
    </MenuItem>
  );
};
