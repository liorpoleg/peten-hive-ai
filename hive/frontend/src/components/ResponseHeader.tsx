import EditIcon from "@mui/icons-material/Edit";
import Avatar from "@mui/material/Avatar";
import Card from "@mui/material/Card";
import CardHeader from "@mui/material/CardHeader";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";
import { ReactNode } from "react";

import { useManagementUsersRetrieveSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { AssignmentResponse, HelpResponse } from "src/backend/api/core.schemas";
import { UserAvatar } from "src/components/Avatar";
import { HelpStatusIcon } from "src/routes/(help)/-components/HelpStatusIcon";
import { AssignmentStatusIcon } from "src/routes/course/-components/assignments/AssignmentStatusIcon";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { formatDate } from "src/utils/formatDate";
import { avatarColor } from "src/utils/userColors";

type ThreadResponseType = AssignmentResponse | HelpResponse;

export const ResponseAvatar = <Type extends ThreadResponseType>({
  response,
  children,
  size = 75,
}: {
  response: Type;
  children: ReactNode;
  size?: number;
}) => {
  const theme = useTheme();
  const { isChecker, isHanich, id } = useImmutableUserData();

  const { data: user } = useManagementUsersRetrieveSuspense(response.user);

  const right =
    (user.clearance < Clearance.Checker && isChecker) ||
    (user.clearance >= Clearance.Checker && isHanich);

  return (
    <Stack
      direction={right ? "row" : "row-reverse"}
      spacing={2}
      sx={{ alignItems: "flex-end" }}
    >
      <Avatar
        sx={{
          backgroundColor:
            response.user == id
              ? theme.palette.primary.main
              : avatarColor(user.gender, user.clearance),
          width: size,
          height: size,
          boxShadow: theme.shadows[3],
          p: 0,
          m: 0,
          ...(response.segel_only ? { opacity: 0.25 } : {}),
        }}
      >
        <UserAvatar user={user} size={size} />
      </Avatar>
      <Card
        elevation={3}
        sx={{
          overflow: "visible",
          position: "relative",
          zIndex: "1",

          "&::after": {
            content: '""',
            position: "absolute",
            borderRadius: "0 0 50% 50%",
            width: 0,
            height: 0,
            right: right ? "auto" : "-25px",
            left: right ? "-25px" : "auto",
            bottom: "20px",
            zIndex: -1,
            border: "22px solid",
            borderColor: "transparent",
            boxShadow: `${right ? "" : "-"}21px 9px 0px 8px #252525`,
          },
        }}
      >
        {children}
      </Card>
    </Stack>
  );
};

export const ResponseHeader = <Type extends ThreadResponseType>({
  editHandler,
  response,
  fontSize = "1em",
  isAssignmentResponse = true,
  p = 2,
  customActions,
}: {
  editHandler: () => void;
  response: Type;
  fontSize?: string | number;
  isAssignmentResponse?: boolean;
  p?: number;
  customActions?: ReactNode;
}) => {
  const { isChecker } = useImmutableUserData();

  const { data: user } = useManagementUsersRetrieveSuspense(response.user);

  const date = response.date ? `at ${formatDate(new Date(response.date))}` : "";

  const title = isAssignmentResponse ? (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        flexWrap: "wrap",
      }}
    >
      <AssignmentStatusIcon
        status={(response as AssignmentResponse).response_type}
      />
      <span style={{ paddingLeft: "0.5em" }}>{response.response_type}</span>
      <span style={{ paddingLeft: "0.5em" }}>
        {response.segel_only && <b>(segel only, status invisible to student)</b>}
      </span>
    </div>
  ) : (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        flexWrap: "wrap",
      }}
    >
      <HelpStatusIcon status={(response as HelpResponse).response_type} />
      <span style={{ paddingLeft: "0.5em" }}>{response.response_type}</span>
      <span style={{ paddingLeft: "0.5em" }}>
        {response.segel_only && <b>(segel only, status invisible to student)</b>}
      </span>
    </div>
  );

  const hidden = response.hide_checker_name ? <i>(hidden)</i> : "";

  const subheader = (
    <div>
      {user.display_name} {hidden} {date}
    </div>
  );
  return (
    <CardHeader
      action={
        <>
          {customActions}
          {isChecker && (
            <IconButton onClick={editHandler}>
              <EditIcon />
            </IconButton>
          )}
        </>
      }
      title={title}
      slotProps={{
        title: { variant: "subtitle1", fontSize },
        subheader: { variant: "subtitle2", fontSize },
      }}
      subheader={subheader}
      sx={{ opacity: response.segel_only ? 0.25 : undefined, p }}
    />
  );
};
