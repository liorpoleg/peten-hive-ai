import CloseIcon from "@mui/icons-material/Close";
import Card from "@mui/material/Card";
import CardHeader from "@mui/material/CardHeader";
import IconButton from "@mui/material/IconButton";
import { QueryKey, useQueryClient } from "@tanstack/react-query";

import {
  useManagementUsersRetrieveSuspense,
  useNotificationDestroy,
} from "src/backend/api/core";
import { NotificationNested } from "src/backend/api/core.schemas";
import { CardAvatar } from "src/components/Avatar";
export const Alert = ({
  notification,
  isActive = true,
  queryKey,
}: {
  notification: NotificationNested;
  isActive?: boolean;
  queryKey: QueryKey;
}) => {
  // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
  const { data: user } = useManagementUsersRetrieveSuspense(notification.from_user!);
  const destroyMutation = useNotificationDestroy();
  const queryClient = useQueryClient();

  return (
    <Card raised sx={{ mt: 1 }}>
      <CardHeader
        avatar={<CardAvatar user={user} />}
        action={
          <IconButton
            sx={{
              transition: "opacity 0.2s ease-in-out",
              opacity: isActive ? 1 : 0.2,
            }}
            onClick={() => {
              destroyMutation.mutate(
                { id: notification.id },
                {
                  onSuccess: () => {
                    queryClient.invalidateQueries({ queryKey });
                  },
                },
              );
            }}
          >
            <CloseIcon />
          </IconButton>
        }
        title={notification.comment}
        subheader={`Alert From ${user.display_name}`}
        sx={{
          "& .MuiCardHeader-content": {
            display: "flex",
            flexDirection: "column-reverse",
          },
        }}
      />
    </Card>
  );
};
