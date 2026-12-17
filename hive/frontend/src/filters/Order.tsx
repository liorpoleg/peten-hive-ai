import ArrowDownwardIcon from "@mui/icons-material/ArrowDownward";
import ArrowUpwardIcon from "@mui/icons-material/ArrowUpward";
import PivotTableChartIcon from "@mui/icons-material/PivotTableChart";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";

export const UpDownOrder = <UpValue, DownValue>({
  setOrder,
  order,
  upValue,
  downValue,
  title,
}: {
  setOrder: (value: UpValue | DownValue) => void;
  order: UpValue | DownValue;
  upValue: UpValue;
  downValue: DownValue;
  title: string;
}) => (
  <Tooltip title={title}>
    <IconButton
      onClick={() => {
        setOrder(order == upValue ? downValue : upValue);
      }}
    >
      {order == upValue ? <ArrowUpwardIcon /> : <ArrowDownwardIcon />}
    </IconButton>
  </Tooltip>
);

export const LeftRightOrder = <LeftValue, RightValue>({
  setOrder,
  order,
  upValue,
  downValue,
  title,
}: {
  setOrder: (value: LeftValue | RightValue) => void;
  order: LeftValue | RightValue;
  upValue: LeftValue;
  downValue: RightValue;
  title: string;
}) => (
  <Tooltip title={title}>
    <IconButton
      onClick={() => {
        setOrder(order == upValue ? downValue : upValue);
      }}
    >
      <PivotTableChartIcon />
    </IconButton>
  </Tooltip>
);
