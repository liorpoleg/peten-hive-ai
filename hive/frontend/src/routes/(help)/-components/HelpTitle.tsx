import OpenInNewIcon from "@mui/icons-material/OpenInNew";
import Breadcrumbs from "@mui/material/Breadcrumbs";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";

import { Help, HelpTypeEnum } from "src/backend/api/core.schemas";
import { IconButton, Link } from "src/components/Links";
import { TitleStack } from "src/components/TitleStack";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const HelpTitle = ({
  help,
  singular = false,
  isActive,
}: {
  help: Help;
  singular?: boolean;
  isActive: boolean;
}) => {
  const { isChecker, isSegel } = useImmutableUserData();

  const link = help.help_type == HelpTypeEnum.Chat ? "chat" : "help";

  const helpType =
    isSegel && help.help_type == HelpTypeEnum.Chat
      ? `${help.visibility ?? ""} Chat`
      : help.help_type;
  return (
    <TitleStack justifyContent="space-between">
      {!help.for_exercise && (
        <Typography
          variant={singular ? "h3" : "body1"}
          sx={{
            fontSize: singular ? (theme) => theme.typography.h3.fontSize : "0.8rem",
          }}
        >
          {helpType}
          {help.title && ` / ${help.title}`}
        </Typography>
      )}
      {help.for_exercise && (
        <Breadcrumbs
          dir="auto"
          sx={{
            fontSize: (theme) =>
              singular ? theme.typography.h3.fontSize : "0.8rem",
          }}
        >
          {isChecker ? (
            <Link
              to="/course/$subject"
              params={{
                subject: help.for_exercise.parent_subject,
              }}
            >
              {help.for_exercise.parent_subject_symbol}.{" "}
              {help.for_exercise.parent_subject_name}
            </Link>
          ) : (
            <span dir="auto">{help.for_exercise.parent_subject_symbol}</span>
          )}

          {isChecker ? (
            <Link
              to="/course/$subject/$module"
              params={{
                subject: help.for_exercise.parent_subject,
                module: help.for_exercise.parent_module,
              }}
            >
              {help.for_exercise.parent_module_order} -{" "}
              {help.for_exercise.parent_module_name}
            </Link>
          ) : (
            <span dir="auto">{help.for_exercise.parent_module_name}</span>
          )}

          <Link
            to="/course/$subject/$module/$exercise"
            params={{
              subject: help.for_exercise.parent_subject,
              module: help.for_exercise.parent_module,
              exercise: help.for_exercise.id,
            }}
            hash={help.user.toString()}
          >
            {isChecker && `${help.for_exercise.order} - `}
            {help.for_exercise.name}
          </Link>

          {help.title && (
            <Typography
              sx={{
                fontSize: (theme) =>
                  singular ? theme.typography.h3.fontSize : "0.8rem",
              }}
            >
              {help.title}
            </Typography>
          )}
        </Breadcrumbs>
      )}

      <Tooltip title={`Go to ${link} page`}>
        <IconButton
          to={`/${link}/$id`}
          params={{
            id: help.id,
          }}
          color="secondary"
          sx={{
            transition: "opacity 0.2s ease-in-out",
            opacity: isActive ? 1 : 0.2,
          }}
        >
          <OpenInNewIcon />
        </IconButton>
      </Tooltip>
    </TitleStack>
  );
};
