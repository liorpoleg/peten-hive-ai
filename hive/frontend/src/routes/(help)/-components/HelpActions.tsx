import NotificationImportantIcon from "@mui/icons-material/NotificationImportant";
import NotificationsActiveIcon from "@mui/icons-material/NotificationsActive";
import NotificationsOffIcon from "@mui/icons-material/NotificationsOff";
import ButtonBase from "@mui/material/ButtonBase";
import Chip from "@mui/material/Chip";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import { useQueryClient } from "@tanstack/react-query";
import { useNavigate, useRouterState } from "@tanstack/react-router";

import {
  useHelpSubscribeUpdate,
  useHelpUnsubscribeUpdate,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import { Help as HelpType, HelpTypeEnum } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { HelpEdit } from "src/backend/forms/Help";
import { NotificationCreate } from "src/backend/forms/Notification";
import { Link } from "src/components/Links";
import { StatusChip } from "src/components/StatusChip";
import { HelpStatusIcon } from "src/routes/(help)/-components/HelpStatusIcon";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const HanichHelpActions = ({ help }: { help: HelpType }) => (
  <Grid container spacing={0} justifyContent="space-between" alignItems="center">
    <Grid>
      <StatusChip
        icon={<HelpStatusIcon status={help.help_status} />}
        label={help.help_status}
        sx={{ fontSize: "0.75rem" }}
      />
    </Grid>
  </Grid>
);

export const HelpActions = ({
  help,
  isActive,
}: {
  help: HelpType;
  isActive: boolean;
}) => {
  const isChat = help.help_type == HelpTypeEnum.Chat;

  const { isSegel } = useImmutableUserData();

  const { data: user } = useManagementUsersRetrieveSuspense(help.user);

  const subscriptionMutation = useHelpSubscribeUpdate();
  const unsubscribeMutation = useHelpUnsubscribeUpdate();

  const queryClient = useQueryClient();

  const toggleSubscription = () => {
    const mutation = help.is_subscribed ? unsubscribeMutation : subscriptionMutation;
    mutation.mutate(
      { id: help.id },
      {
        onSuccess: () => {
          queryClient.invalidateQueries({
            queryKey: ["api", "core", "help"],
          });
        },
      },
    );
  };

  const isInChatOrHelp = useRouterState({
    select: (state) =>
      state.location.pathname.startsWith("/chat/") ||
      state.location.pathname.startsWith("/help/"),
  });
  const navigate = useNavigate();

  const onDestroyHandler = () => {
    if (isInChatOrHelp) {
      navigate({ to: isChat ? "/chat" : "/help", replace: true });
    }
  };

  return (
    <Grid container spacing={0} justifyContent="space-between" alignItems="center">
      <Grid>
        {isSegel ? (
          <Link to="/mentor/students" search={{ id: user.id }} color="#fff">
            <Chip
              component={ButtonBase}
              label={user.display_name}
              sx={{
                cursor: "pointer",
                fontSize: "0.75rem",
                mr: 1,
                "&:hover": {
                  color: "rgba(255,255,255,.8)",
                  bgcolor: "rgba(255, 255, 255, 0.4)",
                },
                transition: (theme) =>
                  theme.transitions.create(["background-color", "color"]),
              }}
            />
          </Link>
        ) : (
          <Chip label={user.display_name} sx={{ fontSize: "0.75rem", mr: 1 }} />
        )}
        <StatusChip
          icon={<HelpStatusIcon status={help.help_status} />}
          label={help.help_status}
          sx={{ fontSize: "0.75rem" }}
        />
      </Grid>
      <Grid
        sx={{
          transition: "opacity 0.2s ease-in-out",
          opacity: isActive ? 1 : 0.2,
          fontSize: "0.5rem",
        }}
      >
        {isSegel && (
          <ObjectButton edit icon name={isChat ? "Chat" : "Help"}>
            {(closeCallback) => (
              <HelpEdit
                id={help.id}
                onUpdate={closeCallback}
                onCancel={closeCallback}
                onDestroy={() => {
                  closeCallback();
                  onDestroyHandler();
                }}
              />
            )}
          </ObjectButton>
        )}
        <Tooltip
          title={
            help.is_subscribed
              ? "Subscribed to notifications, click to unsubscribe"
              : "Click to subscribe to notifications"
          }
        >
          <IconButton onClick={toggleSubscription} color="primary">
            {help.is_subscribed ? (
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
              assignment={undefined}
              help={help.id}
              onCreate={closeCallback}
              onCancel={closeCallback}
              extra={{ user: help.user }}
            />
          )}
        </ObjectButton>
      </Grid>
    </Grid>
  );
};
