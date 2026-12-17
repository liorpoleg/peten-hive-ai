import BlurCircularIcon from "@mui/icons-material/BlurCircular";
import CheckCircle from "@mui/icons-material/CheckCircle";
import Flaky from "@mui/icons-material/Flaky";
import PlayCircleOutlineIcon from "@mui/icons-material/PlayCircleOutline";
import RadioButtonCheckedIcon from "@mui/icons-material/RadioButtonChecked";
import Box from "@mui/material/Box";
import { Theme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";

import { QueueRuleEnum } from "src/backend/api/core.schemas";

const arrowColor = (theme: Theme, rule: QueueRuleEnum, isLecture: boolean) => {
  if (isLecture) {
    return theme.palette.info.main;
  }
  switch (rule) {
    case QueueRuleEnum.Choose:
      return theme.palette.info.main;
    case QueueRuleEnum.Wait_For_Done:
      return theme.palette.success.dark;
    case QueueRuleEnum.Wait_For_AutoChecks:
      return theme.palette.success.light;
    case QueueRuleEnum.Wait_For_Submitted:
      return theme.palette.warning.main;
  }
};

const arrowIcon = (
  status: QueueRuleEnum,
  continue_on_redo: boolean,
  isLecture: boolean,
) => {
  if (isLecture) {
    return (
      <Tooltip title="Lecture - Continues Immediately">
        <PlayCircleOutlineIcon />
      </Tooltip>
    );
  }
  const continue_on_redo_tooltip = continue_on_redo ? " - Continues on Redo" : "";
  switch (status) {
    case QueueRuleEnum.Choose:
      return (
        <Tooltip title="Student can choose">
          <RadioButtonCheckedIcon />
        </Tooltip>
      );
    case QueueRuleEnum.Wait_For_Done:
      return (
        <Tooltip title={QueueRuleEnum.Wait_For_Done + continue_on_redo_tooltip}>
          <CheckCircle />
        </Tooltip>
      );
    case QueueRuleEnum.Wait_For_AutoChecks:
      return (
        <Tooltip
          title={QueueRuleEnum.Wait_For_AutoChecks + continue_on_redo_tooltip}
        >
          <BlurCircularIcon />
        </Tooltip>
      );

    case QueueRuleEnum.Wait_For_Submitted:
      return (
        <Tooltip title={QueueRuleEnum.Wait_For_Submitted + continue_on_redo_tooltip}>
          <Flaky />
        </Tooltip>
      );
  }
};

export const Arrow = ({
  rule,
  continue_on_redo,
  isLecture,
}: {
  rule: QueueRuleEnum;
  continue_on_redo: boolean;
  isLecture: boolean;
}) => (
  <Box
    sx={{
      mr: 1.5,
      ml: 0.5,
      p: 0,
      position: "relative",
      zIndex: 1,
      height: "60px",
      ...(continue_on_redo &&
        !isLecture &&
        rule != QueueRuleEnum.Choose && {
          borderLeft: (theme) => "3px solid " + theme.palette.error.dark,
        }),
    }}
  >
    <Box
      sx={{
        position: "absolute",
        borderTop: "30px solid transparent",
        borderBottom: "30px solid transparent",
        borderLeft: (theme) => "30px solid " + arrowColor(theme, rule, isLecture),
        margin: 0,
        zIndex: -1,
      }}
    />
    <Box
      sx={{
        marginTop: "18px",
      }}
    >
      {arrowIcon(rule, continue_on_redo, isLecture)}
    </Box>
  </Box>
);
