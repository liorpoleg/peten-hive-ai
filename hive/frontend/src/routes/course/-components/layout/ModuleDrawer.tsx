import Segment from "@mui/icons-material/Segment";
import Collapse from "@mui/material/Collapse";
import Divider from "@mui/material/Divider";
import Drawer from "@mui/material/Drawer";
import IconButton from "@mui/material/IconButton";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import BaseListItemButton from "@mui/material/ListItemButton";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import { useTheme } from "@mui/material/styles";
import useMediaQuery from "@mui/material/useMediaQuery";
import { useNavigate, useRouterState } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import {
  useCourseModulesListSuspense,
  useCourseSubjectsRetrieveSuspense,
} from "src/backend/api/core";
import { Module } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { ModuleCreate } from "src/backend/forms/Module";
import { Boundary } from "src/components/Boundary";
import { ExpandIcon } from "src/components/ExpandIcon";
import { ListItemButton } from "src/components/Links";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { ExerciseList } from "./ExerciseList";
import { SyncStatus } from "./SyncStatus";

const ModuleDrawerItemHeader = ({
  name,
  order = "",
}: {
  name: string;
  order?: string;
}) => (
  <>
    <ListItemIcon>
      <Segment />
    </ListItemIcon>
    <ListItemText sx={{ "& .MuiTypography-root": { textAlign: "left" } }}>
      {order ? order + " - " : ""}
      {name}
    </ListItemText>
  </>
);

const ModuleDrawerItem = ({
  currentModule,
  currentExercise,
  currentSubject,
  module,
  onNavigate,
}: {
  currentModule: number | boolean;
  currentExercise: number | boolean;
  currentSubject: number;
  module: Module;
  onNavigate: () => void;
}) => {
  const [open, setOpen] = useState(currentModule == module.id);

  const { isChecker } = useImmutableUserData();

  useEffect(() => {
    if (currentModule == module.id) {
      setOpen(true);
    } else if (isChecker) {
      setOpen(false);
    }
  }, [isChecker, currentModule, module]);

  const userId = useRouterState({ select: (state) => state.location.hash });

  const content = (
    <>
      <ModuleDrawerItemHeader
        name={module.name}
        order={isChecker ? module.order : undefined}
      />
      <IconButton
        onClick={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setOpen(!open);
        }}
        size="small"
        sx={{ mr: 1 }}
      >
        <ExpandIcon expanded={open} />
      </IconButton>
    </>
  );

  return (
    <>
      <ListItem disablePadding>
        {isChecker ? (
          <ListItemButton
            selected={currentModule == module.id && !currentExercise}
            to="/course/$subject/$module"
            params={{
              subject: currentSubject,
              module: module.id,
            }}
            hash={userId}
            onClick={onNavigate}
            sx={{ pr: 0 }}
          >
            {content}
          </ListItemButton>
        ) : (
          <BaseListItemButton
            onClick={() => {
              setOpen(!open);
            }}
            sx={{ pr: 0 }}
          >
            {content}
          </BaseListItemButton>
        )}
      </ListItem>
      <Collapse in={open} unmountOnExit>
        <Boundary ui>
          <ExerciseList
            currentModule={module.id}
            currentExercise={currentExercise}
            currentSubject={currentSubject}
            module={module}
            onNavigate={onNavigate}
          />
        </Boundary>
      </Collapse>
    </>
  );
};

const ModuleDrawerItems = ({
  currentSubject,
  currentModule,
  currentExercise,
  onNavigate,
}: {
  currentSubject: number;
  currentModule: number | false;
  currentExercise: number | false;
  onNavigate: () => void;
}) => {
  const { data } = useCourseModulesListSuspense({
    parent_subject__id: currentSubject,
  });

  const { data: subject } = useCourseSubjectsRetrieveSuspense(currentSubject);

  const { isSegel } = useImmutableUserData();
  const navigate = useNavigate();

  return (
    <SyncStatus courseObject={subject} hideError>
      {data.map((module) => (
        <ModuleDrawerItem
          key={module.id}
          currentModule={currentModule}
          currentExercise={currentExercise}
          currentSubject={currentSubject}
          module={module}
          onNavigate={onNavigate}
        />
      ))}
      {isSegel && (
        <>
          <Divider />
          <ListItem>
            <ObjectButton
              edit={false}
              icon={false}
              name="Module"
              sx={{ width: "100%" }}
            >
              {(closeCallback) => (
                <ModuleCreate
                  parentSubject={currentSubject}
                  onCreate={(module) => {
                    closeCallback();
                    setTimeout(
                      () =>
                        navigate({
                          to: "/course/$subject/$module",
                          params: {
                            subject: currentSubject,
                            module: module.id,
                          },
                        }),
                      100,
                    );
                  }}
                  onCancel={closeCallback}
                />
              )}
            </ObjectButton>
          </ListItem>
        </>
      )}
    </SyncStatus>
  );
};

const ModuleDrawerContent = ({
  currentSubject,
  currentModule,
  currentExercise,
  onNavigate,
}: {
  currentSubject: number | false;
  currentModule: number | false;
  currentExercise: number | false;
  onNavigate: () => void;
}) => {
  const enabled = !!currentSubject;

  return (
    enabled && (
      <Boundary ui>
        <List sx={{ pt: 0, mt: 0 }}>
          <ModuleDrawerItems
            currentSubject={currentSubject}
            currentModule={currentModule}
            currentExercise={currentExercise}
            onNavigate={onNavigate}
          />
          <Divider />
        </List>
      </Boundary>
    )
  );
};

const ModuleDrawerSmall = ({
  currentSubject,
  currentModule,
  currentExercise,
  open,
  onNavigate,
}: {
  currentSubject: number | false;
  currentModule: number | false;
  currentExercise: number | false;
  open: boolean;
  onNavigate: () => void;
}) => {
  const theme = useTheme();
  return (
    <Drawer
      variant="temporary"
      anchor="left"
      open={open}
      slotProps={{
        paper: {
          sx: {
            width: theme.drawerWidth,
            top: `${theme.subjectBarHeight + theme.navBarHeight}px`,
          },
        },
      }}
      sx={{
        zIndex: theme.zIndex.drawer,
        display: { xs: "block", md: "none" },
      }}
      keepMounted
    >
      <ModuleDrawerContent
        currentSubject={currentSubject}
        currentModule={currentModule}
        currentExercise={currentExercise}
        onNavigate={onNavigate}
      />
    </Drawer>
  );
};

const ModuleDrawerLarge = ({
  currentSubject,
  currentModule,
  currentExercise,
  open,
  onNavigate,
}: {
  currentSubject: number | false;
  currentModule: number | false;
  currentExercise: number | false;
  open: boolean;
  onNavigate: () => void;
}) => {
  const theme = useTheme();
  const enabled = !!currentSubject;

  return (
    <Drawer
      variant="permanent"
      anchor="left"
      open={open}
      slotProps={{
        paper: {
          sx: {
            width: theme.drawerWidth,
            left: enabled && open ? 0 : -theme.drawerWidth,
            boxSizing: "border-box",
            transition: "left 0.5s ease-in-out",
            height: `calc(100% - ${theme.subjectBarHeight + theme.navBarHeight}px)`,
            top: `${theme.subjectBarHeight + theme.navBarHeight}px`,
          },
        },
      }}
      sx={{
        width: 0,
        flexShrink: 0,
        position: "fixed",
        zIndex: theme.zIndex.drawer,
        display: { xs: "none", md: "block" },
      }}
    >
      <ModuleDrawerContent
        currentSubject={currentSubject}
        currentModule={currentModule}
        currentExercise={currentExercise}
        onNavigate={onNavigate}
      />
    </Drawer>
  );
};

export const ModuleDrawer = ({
  currentSubject,
  currentModule,
  currentExercise,
  open,
  onNavigate,
}: {
  currentSubject: number | false;
  currentModule: number | false;
  currentExercise: number | false;
  open: boolean;
  onNavigate: () => void;
}) => {
  const theme = useTheme();
  const isSm = useMediaQuery(theme.breakpoints.down("md"));

  return isSm ? (
    <ModuleDrawerSmall
      currentSubject={currentSubject}
      currentModule={currentModule}
      currentExercise={currentExercise}
      open={open}
      onNavigate={onNavigate}
    />
  ) : (
    <ModuleDrawerLarge
      currentSubject={currentSubject}
      currentModule={currentModule}
      currentExercise={currentExercise}
      open={open}
      onNavigate={onNavigate}
    />
  );
};
