import Assignment from "@mui/icons-material/Assignment";
import BlurCircularIcon from "@mui/icons-material/BlurCircular";
import CheckCircle from "@mui/icons-material/CheckCircle";
import Flaky from "@mui/icons-material/Flaky";
import RadioButtonChecked from "@mui/icons-material/RadioButtonChecked";
import RadioButtonUnchecked from "@mui/icons-material/RadioButtonUnchecked";
import ReplayCircleFilledIcon from "@mui/icons-material/ReplayCircleFilled";
import { purple } from "@mui/material/colors";

import {
  AssignmentStatusEnum,
  AssignmentResponseTypeEnum,
} from "src/backend/api/core.schemas";
export const AssignmentStatusIcon = ({
  status,
}: {
  status?: AssignmentStatusEnum | AssignmentResponseTypeEnum;
}) => {
  switch (status) {
    case AssignmentStatusEnum.Done:
    case AssignmentResponseTypeEnum.Done:
      return <CheckCircle color="success" />;
    case AssignmentStatusEnum.Redo:
    case AssignmentResponseTypeEnum.Redo:
      return <ReplayCircleFilledIcon color="error" />;
    case AssignmentStatusEnum.Work_In_Progress:
    case AssignmentResponseTypeEnum.Work_In_Progress:
      return <RadioButtonChecked color="inherit" sx={{ color: purple[500] }} />;
    case AssignmentStatusEnum.New:
    case AssignmentResponseTypeEnum.Comment:
      return <RadioButtonUnchecked color="info" />;
    case AssignmentStatusEnum.Submitted:
    case AssignmentResponseTypeEnum.Submission:
      return <Flaky color="warning" />;
    case AssignmentStatusEnum.AutoChecked:
    case AssignmentResponseTypeEnum.AutoCheck:
      return <BlurCircularIcon color="success" />;
    default:
      return <Assignment />;
  }
};
