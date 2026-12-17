import CheckCircle from "@mui/icons-material/CheckCircle";
import HelpIcon from "@mui/icons-material/Help";
import RadioButtonUnchecked from "@mui/icons-material/RadioButtonUnchecked";

import { HelpResponseTypeEnum, HelpStatusEnum } from "src/backend/api/core.schemas";

export const HelpStatusIcon = ({
  status,
}: {
  status: HelpStatusEnum | HelpResponseTypeEnum | null;
}) => {
  switch (status) {
    case HelpStatusEnum.Resolved:
    case HelpResponseTypeEnum.Resolve:
      return <CheckCircle color="success" />;

    case HelpStatusEnum.Open:
      return <HelpIcon color="error" />;
    case HelpResponseTypeEnum.Comment:
    default:
      return <RadioButtonUnchecked color="info" />;
  }
};
