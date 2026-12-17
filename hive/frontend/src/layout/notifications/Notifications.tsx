import DoneAllIcon from "@mui/icons-material/DoneAll";
import MarkAsUnreadIcon from "@mui/icons-material/MarkAsUnread";
import MarkunreadIcon from "@mui/icons-material/Markunread";
import NotificationsActiveIcon from "@mui/icons-material/NotificationsActive";
import NotificationsNoneIcon from "@mui/icons-material/NotificationsNone";
import Badge from "@mui/material/Badge";
import Box from "@mui/material/Box";
import Divider from "@mui/material/Divider";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState } from "react";

import {
  useNotificationDestroy,
  useNotificationListSuspense,
  useNotificationPartialUpdate,
} from "src/backend/api/core";
import { AppBarMenu } from "src/layout/Menu";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import NotificationWorker from "src/worker?worker&url";

import { messageWorker } from "./messageWorker";
import { SingleNotification } from "./SingleNotification";

export const Notifications = () => {
  const { isChecker } = useImmutableUserData();

  const [showAll, setShowAll] = useState(false);

  /**
   * `null` until the first data arrives, then the last received
   * notification's id, `-Infinity` when there's no notifications.
   */
  const lastNotificationId = useRef<number>(null);

  const queryClient = useQueryClient();

  const { data: notifications } = useNotificationListSuspense(
    isChecker && !showAll ? { was_read: false } : {},
    {
      query: {
        refetchInterval: 10000,
        refetchIntervalInBackground: true,
      },
    },
  );

  useEffect(() => {
    navigator.serviceWorker.register(NotificationWorker, {
      type: "module",
      scope: "/",
    });
  }, []);

  const unreadNotifications = useMemo(
    () => notifications.filter((n) => !n.was_read),
    [notifications],
  );
  const unreadCount = unreadNotifications.length;

  useEffect(() => {
    if (Notification.permission === "default") {
      Notification.requestPermission();
    }

    if (lastNotificationId.current !== null) {
      const newUnreadNotifications = unreadNotifications.filter(
        // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
        (n) => n.id > lastNotificationId.current!,
      );
      if (newUnreadNotifications.length > 0) {
        messageWorker({
          type: "notifications",
          notifications: newUnreadNotifications,
        });
      }
    }
    lastNotificationId.current = Math.max(
      ...notifications.map((n) => n.id),
      // include last notification in case it was deleted and doesn't exist anymore
      lastNotificationId.current ?? -Infinity,
    );

    queryClient.invalidateQueries({
      queryKey: ["api", "core", "course", "exercises"],
    });
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "course", "modules"],
    });
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "course", "subjects"],
    });
    queryClient.invalidateQueries({ queryKey: ["api", "core", "assignments"] });
    queryClient.invalidateQueries({ queryKey: ["api", "core", "help"] });
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "management", "users", "me"],
    });
  }, [unreadNotifications, notifications, queryClient]);

  const destroyMutation = useNotificationDestroy();
  const updateMutation = useNotificationPartialUpdate();
  const update = () => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "notification"],
    });
  };

  const clearAll = () => {
    notifications.map((notification) => {
      if (notification.from_user) {
        updateMutation.mutate(
          { id: notification.id, data: { was_read: true } },
          { onSuccess: update },
        );
      } else {
        destroyMutation.mutate({ id: notification.id }, { onSuccess: update });
      }
    });
  };

  return (
    <AppBarMenu
      title="Notifications"
      icon={
        unreadCount === 0 ? (
          <NotificationsNoneIcon />
        ) : (
          <Badge badgeContent={unreadCount} color="secondary">
            <NotificationsActiveIcon />
          </Badge>
        )
      }
    >
      {(onClose) => [
        <Box key="header" display="flex" alignItems="center" px={2} py={1} gap={1}>
          <Tooltip title="Mark all as read">
            <span>
              <IconButton
                onClick={clearAll}
                size="small"
                sx={{ p: 0.5 }}
                disabled={unreadCount === 0}
              >
                <DoneAllIcon sx={{ mr: 0, ml: 0 }} />
              </IconButton>
            </span>
          </Tooltip>
          {isChecker && (
            <>
              <Box flexGrow={1} />
              <Tooltip
                title={`Show ${showAll ? "only unread" : "all"} notifications`}
              >
                <IconButton
                  onClick={() => {
                    setShowAll((prev) => !prev);
                  }}
                  size="small"
                  sx={{ p: 0.5 }}
                >
                  {showAll ? (
                    <MarkunreadIcon sx={{ mr: 0, ml: 0 }} />
                  ) : (
                    <MarkAsUnreadIcon sx={{ mr: 0, ml: 0 }} />
                  )}
                </IconButton>
              </Tooltip>
            </>
          )}
        </Box>,
        ...notifications.flatMap((notification) => [
          <SingleNotification
            key={notification.id}
            notification={notification}
            onClose={onClose}
            isRead={notification.was_read}
          />,
          <Divider
            key={`${notification.id}-divider`}
            style={{ marginTop: 2, marginBottom: 2 }} // not using sx to have higher specificity over MUI styles
          />,
        ]),
      ]}
    </AppBarMenu>
  );
};
