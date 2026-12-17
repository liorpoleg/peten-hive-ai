import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useRef } from "react";

import {
  useNotificationList,
  useNotificationDestroy,
  useNotificationPartialUpdate,
} from "src/backend/api/core";
import { NotificationListParams } from "src/backend/api/core.schemas";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const useClearHelpNotifications = (helpId: number) => {
  const { isChecker } = useImmutableUserData();
  const params: NotificationListParams = isChecker ? { was_read: false } : {};

  const { data: filteredNotifications = [] } = useNotificationList(params, {
    query: {
      select: (data) => data.filter((n) => n.help === helpId),
    },
  });

  const queryClient = useQueryClient();
  const destroyMutation = useNotificationDestroy();
  const updateMutation = useNotificationPartialUpdate();
  const processingIds = useRef<Set<number>>(new Set());

  const clearNotifications = useCallback(() => {
    const notificationsToErase = filteredNotifications.filter(
      (n) => !processingIds.current.has(n.id),
    );

    if (notificationsToErase.length === 0) return;

    notificationsToErase.forEach((n) => processingIds.current.add(n.id));

    const promises = notificationsToErase.map((notif) => {
      const deleteNotifId = {
        onSettled: () => processingIds.current.delete(notif.id),
      };

      if (!notif.from_user) {
        return destroyMutation.mutateAsync({ id: notif.id }, deleteNotifId);
      }

      return updateMutation.mutateAsync(
        {
          id: notif.id,
          data: { was_read: true },
        },
        deleteNotifId,
      );
    });

    Promise.all(promises).then(() => {
      queryClient.invalidateQueries({
        queryKey: ["api", "core", "notification"],
      });
      queryClient.invalidateQueries({
        queryKey: ["api", "core", "help"],
      });
    });
  }, [filteredNotifications, destroyMutation, updateMutation, queryClient]);

  return {
    clearNotifications,
    filteredNotifications,
  };
};
