import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import useMediaQuery from "@mui/material/useMediaQuery";
import { useRouterState } from "@tanstack/react-router";
import { ReactNode, useEffect, useState } from "react";

import { Boundary } from "src/components/Boundary";
import { ModuleDrawer } from "src/routes/course/-components/layout/ModuleDrawer";
import { SubjectBar } from "src/routes/course/-components/layout/SubjectBar";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

const getCurrent = (id?: string) => (id ? parseInt(id) : false);
export const CourseLayout = ({ children }: { children?: ReactNode }) => {
  const theme = useTheme();
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  const [subjectId, moduleId, exerciseId] = pathname.split("/").slice(2);

  const isSm = useMediaQuery(theme.breakpoints.down("md"));

  const currentSubject = getCurrent(subjectId);
  const currentModule = getCurrent(moduleId);
  const currentExercise = getCurrent(exerciseId);
  const [open, setOpen] = useState(!isSm);

  const { isHanich } = useImmutableUserData();
  const alwaysOpen = isHanich && !currentModule;

  const toggleOpen = () => {
    setOpen(!open);
  };

  const onNavigate = () => {
    if (isSm) {
      setOpen(false);
    }
  };

  useEffect(() => {
    if (isSm) {
      setOpen(false);
    }
  }, [isSm]);

  return (
    <>
      <div />
      <SubjectBar
        currentSubject={currentSubject}
        toggleOpen={toggleOpen}
        alwaysOpen={alwaysOpen}
        open={alwaysOpen || open}
      />
      <div />
      <ModuleDrawer
        currentSubject={currentSubject}
        currentModule={currentModule}
        currentExercise={currentExercise}
        open={alwaysOpen || open}
        onNavigate={onNavigate}
      />

      <Box
        sx={{
          mt: `${theme.subjectBarHeight}px`,
          mb: 6,
          ml: { xs: 0, md: currentSubject && open ? `${theme.drawerWidth}px` : 0 },
          transition: "margin-left 0.5s ease-in-out",
        }}
      >
        <Boundary>{children}</Boundary>
      </Box>
    </>
  );
};
