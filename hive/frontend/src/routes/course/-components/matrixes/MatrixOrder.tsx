import AccessTimeIcon from "@mui/icons-material/AccessTime";
import FormatListNumberedIcon from "@mui/icons-material/FormatListNumbered";
import ShuffleIcon from "@mui/icons-material/Shuffle";
import TrendingDownIcon from "@mui/icons-material/TrendingDown";
import TrendingUpIcon from "@mui/icons-material/TrendingUp";
import IconButton from "@mui/material/IconButton";
import Menu from "@mui/material/Menu";
import MenuItem from "@mui/material/MenuItem";
import Tooltip from "@mui/material/Tooltip";
import { useState } from "react";

import { UserOrder } from "./orderUsers";

const orderConfig: Record<UserOrder, { label: string; icon: React.ReactNode }> = {
  [UserOrder.Number]: {
    label: "Order by Student Number",
    icon: <FormatListNumberedIcon />,
  },
  [UserOrder.Progress]: {
    label: "Order by Most Progress",
    icon: <TrendingUpIcon />,
  },
  [UserOrder.ProgressReversed]: {
    label: "Order by Least Progress",
    icon: <TrendingDownIcon />,
  },
  [UserOrder.Random]: {
    label: "Random Order",
    icon: <ShuffleIcon />,
  },
  [UserOrder.WaitingTime]: {
    label: "Order by Waiting Time",
    icon: <AccessTimeIcon />,
  },
};

// Helper to get numeric enum values
const getEnumValues = (enumObj: Record<string, string | number>) =>
  Object.values(enumObj).filter((value) => typeof value === "number");

export const MatrixOrder = ({
  setOrder,
  order,
}: {
  setOrder: (value: UserOrder) => void;
  order: UserOrder;
}) => {
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  return (
    <>
      <Tooltip title={orderConfig[order].label}>
        <IconButton
          onClick={(e) => {
            setAnchorEl(e.currentTarget);
          }}
          size="small"
        >
          {orderConfig[order].icon}
        </IconButton>
      </Tooltip>
      <Menu
        anchorEl={anchorEl}
        open={!!anchorEl}
        onClose={() => {
          setAnchorEl(null);
        }}
      >
        {getEnumValues(UserOrder).map((orderOption) => (
          <Tooltip
            key={orderOption}
            title={orderConfig[orderOption as UserOrder].label}
            placement="right"
          >
            <MenuItem
              onClick={() => {
                setOrder(orderOption as UserOrder);
                setAnchorEl(null);
              }}
              selected={order === (orderOption as UserOrder)}
            >
              {orderConfig[orderOption as UserOrder].icon}
            </MenuItem>
          </Tooltip>
        ))}
      </Menu>
    </>
  );
};
