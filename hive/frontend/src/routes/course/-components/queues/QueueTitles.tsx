import PauseCircleIcon from "@mui/icons-material/PauseCircle";
import Box from "@mui/material/Box";
import Breadcrumbs from "@mui/material/Breadcrumbs";
import { SxProps, Theme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";

import { Queue } from "src/backend/api/core.schemas";
import { Link } from "src/components/Links";
import { TitleStack } from "src/components/TitleStack";

export const QueueTitle = ({
  queue,
  sx,
  disabled = false,
}: {
  queue: Queue;
  sx?: SxProps<Theme> | undefined;
  disabled?: boolean;
}) => (
  <Breadcrumbs dir="auto" sx={sx}>
    {!queue.subject_name && !queue.module_name && !queue.user_name && (
      <Box dir="auto">{queue.program_name}</Box>
    )}
    {queue.subject_name && queue.subject_id && (
      <Link to="/course/$subject" params={{ subject: queue.subject_id }}>
        {queue.subject_symbol}. {queue.subject_name}
      </Link>
    )}
    {queue.module_id && queue.subject_id && (
      <Link
        to="/course/$subject/$module"
        params={{ subject: queue.subject_id, module: queue.module_id }}
      >
        {queue.module_order} - {queue.module_name}
      </Link>
    )}
    {queue.user_id && (
      <Link to="/mentor/students" search={{ id: queue.user_id }}>
        {queue.user_name}
      </Link>
    )}
    {queue.name && (
      <span dir="auto" style={{ color: "white" }}>
        <TitleStack justifyContent="center">
          {queue.name}
          {disabled && (
            <Tooltip title="This item is disabled, and will not be assigned to students">
              <PauseCircleIcon />
            </Tooltip>
          )}
        </TitleStack>
      </span>
    )}
  </Breadcrumbs>
);
