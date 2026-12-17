import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import Tabs from "@mui/material/Tabs";
import { useRouterState } from "@tanstack/react-router";
import { ReactNode } from "react";

import { Boundary } from "src/components/Boundary";
import { Tab } from "src/components/Links";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const MentorNavBar = ({ children }: { children: ReactNode }) => {
  const { isAdmin } = useImmutableUserData();
  const pages = [
    "classes",
    "students",
    "mentees",
    "programs",
    ...(isAdmin ? ["staff"] : []),
  ];

  const pageToPath = (page: string) => `/mentor/${page}`;

  const pathnameStart = useRouterState({
    select: (state) => state.location.pathname.split("/", 3).join("/"),
  });
  const pathIndex = pages.map(pageToPath).indexOf(pathnameStart);

  const theme = useTheme();

  return (
    <>
      <AppBar
        position="fixed"
        sx={{
          top: theme.navBarHeight,
          right: "0",
          justifyContent: "center",
          zIndex: theme.zIndex.subjectBar,
          width: "100%",
          height: theme.subjectBarHeight,
          backgroundColor: "#000000",
        }}
      >
        <Tabs value={pathIndex > -1 ? pathIndex : 0} variant="scrollable">
          {pages.map((name) => (
            <Tab label={name} key={name} to={pageToPath(name)} />
          ))}
        </Tabs>
      </AppBar>
      <Box
        sx={{
          mt: `${theme.subjectBarHeight}px`,
        }}
      >
        <Boundary ui>{children}</Boundary>
      </Box>
    </>
  );
};
