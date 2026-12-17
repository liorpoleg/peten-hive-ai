import CallIcon from "@mui/icons-material/Call";
import HomeIcon from "@mui/icons-material/Home";
import HotelIcon from "@mui/icons-material/Hotel";
import MedicalServicesIcon from "@mui/icons-material/MedicalServices";
import NotListedLocationIcon from "@mui/icons-material/NotListedLocation";
import PanToolIcon from "@mui/icons-material/PanTool";
import SynagogueIcon from "@mui/icons-material/Synagogue";
import WcIcon from "@mui/icons-material/Wc";
import WhereToVoteIcon from "@mui/icons-material/WhereToVote";
import WorkIcon from "@mui/icons-material/Work";
import Badge from "@mui/material/Badge";
import Box from "@mui/material/Box";
import Stack from "@mui/material/Stack";
import { Theme, useTheme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import {
  differenceInSeconds,
  differenceInMinutes,
  differenceInHours,
} from "date-fns";
import { ReactNode, useEffect, useState } from "react";

import { StatusEnum } from "src/backend/api/core.schemas";

const timedStatusValues = [
  StatusEnum.Toilet,
  StatusEnum.Toilet_Request,
  StatusEnum.Raised_Hand,
  StatusEnum.Personal_Talk,
  StatusEnum.Room,
  StatusEnum.Work_Talk,
] as const;

const pad = (n: number) => String(n).padStart(2, "0");
const secondsFromNow = (event: string): string => {
  const hours = differenceInHours(new Date(), new Date(event));
  const minutes = differenceInMinutes(new Date(), new Date(event)) % 60;
  const seconds = differenceInSeconds(new Date(), new Date(event)) % 60;
  if (hours >= 24) return "Days...";
  const formattedHours = hours ? `${pad(hours)}:` : "";
  return `${formattedHours}${pad(minutes)}:${pad(seconds)}`;
};

const statusData = (status: StatusEnum, theme: Theme) => {
  switch (status) {
    case StatusEnum.Present:
      return {
        color: theme.palette.success.main,
        ripple: false,
        icon: <WhereToVoteIcon sx={{ width: "0.7em" }} />,
      };
    case StatusEnum.Raised_Hand:
      return {
        color: theme.palette.error.main,
        ripple: true,
        icon: <PanToolIcon sx={{ width: "0.7em" }} />,
      };
    case StatusEnum.Toilet_Request:
      return {
        color: theme.palette.warning.main,
        ripple: true,
        icon: <WcIcon sx={{ width: "0.7em" }} />,
      };
    case StatusEnum.Toilet:
      return {
        color: theme.palette.info.main,
        ripple: false,
        icon: <WcIcon sx={{ width: "0.7em" }} />,
      };
    case StatusEnum.Personal_Talk:
      return {
        color: theme.palette.grey[500],
        ripple: false,
        icon: <CallIcon sx={{ width: "0.7em" }} />,
      };
    case StatusEnum.Work_Talk:
      return {
        color: theme.palette.grey[500],
        ripple: false,
        icon: <WorkIcon sx={{ width: "0.7em" }} />,
      };
    case StatusEnum.Medical:
      return {
        color: theme.palette.grey[500],
        ripple: false,
        icon: <MedicalServicesIcon sx={{ width: "0.7em" }} />,
      };
    case StatusEnum.Prayer:
      return {
        color: theme.palette.grey[500],
        ripple: false,
        icon: <SynagogueIcon sx={{ width: "0.7em" }} />,
      };
    case StatusEnum.Home:
      return {
        color: theme.palette.grey[500],
        ripple: false,
        icon: <HomeIcon sx={{ width: "0.7em" }} />,
      };
    case StatusEnum.Room:
      return {
        color: theme.palette.grey[500],
        ripple: false,
        icon: <HotelIcon sx={{ width: "0.7em" }} />,
      };
    default:
      return {
        color: theme.palette.grey[500],
        ripple: false,
        icon: <NotListedLocationIcon sx={{ width: "0.7em" }} />,
      };
  }
};

export const StatusBadge = ({
  status,
  time,
  children,
  onClick,
}: {
  status: StatusEnum;
  time: string;
  children: ReactNode;
  onClick?: (event: React.MouseEvent<HTMLSpanElement>) => void;
}) => {
  const [statusTime, setStatusTime] = useState(secondsFromNow(time));

  useEffect(() => {
    const interval = setInterval(() => {
      setStatusTime(secondsFromNow(time));
    }, 1000);
    return () => {
      clearInterval(interval);
    };
  }, [time]);

  useEffect(() => {
    setStatusTime(secondsFromNow(time));
  }, [status, time]);

  const theme = useTheme();
  const { color, ripple, icon } = statusData(status, theme);
  const showTime = timedStatusValues.includes(
    status as (typeof timedStatusValues)[number],
  );

  return (
    <Badge
      overlap="circular"
      badgeContent={
        <Tooltip title={status}>
          <Stack direction="row" alignItems="center">
            <Box sx={{ mr: showTime ? 0.5 : 0 }}>{icon}</Box>
            {showTime && <Box>{statusTime}</Box>}
          </Stack>
        </Tooltip>
      }
      sx={{
        "& .MuiBadge-badge": {
          bgcolor: color,
          border: "none",
          color: "white",
          borderRadius: showTime ? undefined : "50%",
          width: showTime ? undefined : "2em",
          height: showTime ? undefined : "2em",
          p: showTime ? 0.5 : undefined,
          boxShadow: `0 0 0 1px ${theme.palette.background.paper}`,
          top: 0,
          transform: "translate(calc(100% - 0.5em), -25%)",
          transformOrigin: "right top",
          "&::after": {
            color,
            display: ripple ? "block" : "none",
            position: "absolute",
            top: 0,
            left: 0,
            width: "2em",
            height: "2em",
            borderRadius: "50%",
            animation: "ripple 1.2s infinite ease-in-out",
            border: "1px solid",
            content: '""',
            pointerEvents: "none",
            zIndex: -1,
          },
          "@keyframes ripple": {
            "0%": {
              transform: "scale(.8)",
              opacity: 1,
            },
            "100%": {
              transform: "scale(1.7)",
              opacity: 0,
            },
          },
        },
      }}
      onClick={(event) => {
        onClick?.(event);
      }}
    >
      {children}
    </Badge>
  );
};
