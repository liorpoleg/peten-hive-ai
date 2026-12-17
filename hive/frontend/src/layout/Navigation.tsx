import CalendarMonth from "@mui/icons-material/CalendarMonth";
import ChatIcon from "@mui/icons-material/Chat";
import Group from "@mui/icons-material/Group";
import Help from "@mui/icons-material/Help";
import School from "@mui/icons-material/School";
import SupportIcon from "@mui/icons-material/Support";
import Box from "@mui/material/Box";
import Tabs from "@mui/material/Tabs";
import { useRouterState } from "@tanstack/react-router";
import React, { useEffect, useMemo, useState } from "react";

import { Clearance } from "src/backend/api/core.enums";
import { Tab } from "src/components/Links";
import {
  useImmutableUserData,
  useAllUserData,
} from "src/routes/login/-components/hooks";

const studentPages = [
  {
    name: "Course",
    icon: <School />,
    path: "/course" as const,
  },
  {
    name: "Help",
    icon: <Help />,
    path: "/help" as const,
  },
  {
    name: "Chat",
    icon: <ChatIcon />,
    path: "/chat" as const,
  },
];

const schedulePage = {
  name: "Schedule",
  icon: <CalendarMonth />,
  path: "/schedule" as const,
};

const checkerPages = studentPages;

const segelPages = [
  ...studentPages,
  schedulePage,
  {
    name: "Mentor",
    icon: <Group />,
    path: "/mentor" as const,
  },
  {
    name: "Docs",
    icon: <SupportIcon />,
    path: "/docs" as const,
  },
];

const adminPages = segelPages.concat([]);

export const Navigation = () => {
  const rootPath = useRouterState({
    select: (state) => state.location.pathname.split("/")[1],
  });

  const { clearance } = useImmutableUserData();
  const { schedule_enabled } = useAllUserData("schedule_enabled");

  const pageData = useMemo(() => {
    switch (clearance) {
      case Clearance.Admin:
        return adminPages;
      case Clearance.Segel:
        return segelPages;
      case Clearance.Checker:
        return checkerPages;
      default:
        return schedule_enabled ? [...studentPages, schedulePage] : studentPages;
    }
  }, [clearance, schedule_enabled]);

  const startPage = useMemo(
    () => pageData.findIndex((page) => page.path === `/${rootPath}`),
    [rootPath, pageData],
  );

  useEffect(() => {
    if (startPage > -1) {
      setValue(startPage);
    }
  }, [startPage]);
  const [value, setValue] = useState(startPage == -1 ? false : startPage);

  const handleChange = (event: React.SyntheticEvent, newValue: number) => {
    // Changing the Tab to a link component bellow promises that we'll have a mouse event.
    const mouseEvent = event as unknown as React.MouseEvent;

    // Don't change value on open in new tab
    if (!mouseEvent.ctrlKey && !mouseEvent.metaKey) {
      setValue(newValue);
    }
  };

  return (
    <Box display="flex" justifyContent="center" width="100%">
      <Tabs
        value={value}
        onChange={handleChange}
        variant="scrollable"
        scrollButtons={false}
        slotProps={{
          indicator: { style: { background: "white" } },
        }}
        sx={{
          "& .MuiTab-root": {
            textTransform: "none",
            fontWeight: "bold",
          },
        }}
      >
        {pageData.map((page) => (
          <Tab
            icon={page.icon}
            key={page.name}
            label={page.name}
            to={page.path}
            sx={{ "&.Mui-selected": { color: "white" } }}
          />
        ))}
      </Tabs>
    </Box>
  );
};
