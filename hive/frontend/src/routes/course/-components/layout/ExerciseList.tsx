import Assignment from "@mui/icons-material/Assignment";
import SlideshowIcon from "@mui/icons-material/Slideshow";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import { useQueryClient } from "@tanstack/react-query";
import { useNavigate, useRouterState } from "@tanstack/react-router";

import {
  useAssignmentsListSuspense,
  useCourseExercisesListSuspense,
} from "src/backend/api/core";
import { Module } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { ExerciseCreate } from "src/backend/forms/Exercise";
import { ListItemButton } from "src/components/Links";
import { AssignmentStatusIcon } from "src/routes/course/-components/assignments/AssignmentStatusIcon";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { SyncStatus } from "./SyncStatus";

const StudentAssignmentStatus = ({
  module,
  exercise,
}: {
  module: number;
  exercise: number;
}) => {
  const { data: status } = useAssignmentsListSuspense(
    { exercise__parent_module__id: module },
    {
      query: {
        select: (assignments) =>
          assignments.find((assignment) => assignment.exercise == exercise)
            ?.assignment_status,
      },
    },
  );
  return <AssignmentStatusIcon status={status} />;
};

export const ExerciseList = ({
  currentExercise,
  currentModule,
  currentSubject,
  module,
  onNavigate,
}: {
  currentExercise: number | boolean;
  currentModule: number;
  currentSubject: number;
  module: Module;
  onNavigate: () => void;
}) => {
  const { isChecker, isSegel } = useImmutableUserData();

  const queryClient = useQueryClient();

  const { data: exercises } = useCourseExercisesListSuspense({
    parent_module__id: module.id,
  });

  const userId = useRouterState({ select: (state) => state.location.hash });
  const navigate = useNavigate();

  return (
    <SyncStatus courseObject={module} hideError>
      <List component="div" disablePadding>
        {exercises.map((exercise) => (
          <ListItem key={exercise.id} disablePadding>
            <ListItemButton
              sx={{ pl: 4 }}
              selected={currentExercise == exercise.id}
              to="/course/$subject/$module/$exercise"
              params={{
                subject: currentSubject,
                module: module.id,
                exercise: exercise.id,
              }}
              hash={exercise.is_lecture ? undefined : userId}
              onClick={onNavigate}
            >
              <ListItemIcon>
                {exercise.is_lecture ? (
                  <SlideshowIcon />
                ) : isChecker ? (
                  <Assignment />
                ) : (
                  <StudentAssignmentStatus
                    module={module.id}
                    exercise={exercise.id}
                  />
                )}
              </ListItemIcon>
              <ListItemText sx={{ "& .MuiTypography-root": { textAlign: "left" } }}>
                {isChecker ? (
                  <>
                    {exercise.order} - {exercise.name}
                  </>
                ) : (
                  exercise.name
                )}
              </ListItemText>
            </ListItemButton>
          </ListItem>
        ))}
        {isSegel && (
          <ListItem>
            <ObjectButton
              edit={false}
              icon={false}
              name="Exercise / Lecture"
              sx={{ width: "100%" }}
            >
              {(closeCallback) =>
                currentModule && (
                  <ExerciseCreate
                    parentModule={currentModule}
                    onCreate={(exercise) => {
                      closeCallback();
                      setTimeout(
                        () =>
                          navigate({
                            to: "/course/$subject/$module/$exercise",
                            params: {
                              subject: currentSubject,
                              module: currentModule,
                              exercise: exercise.id,
                            },
                          }),
                        100,
                      );
                      queryClient.cancelQueries({
                        queryKey: [
                          "api",
                          "core",
                          "course",
                          "exercises",
                          { parent_module__id: module.id },
                        ],
                      });
                      queryClient.setQueryData(
                        [
                          "api",
                          "core",
                          "course",
                          "exercises",
                          { parent_module__id: module.id },
                        ],
                        [...exercises, exercise],
                      );
                    }}
                    onCancel={closeCallback}
                  />
                )
              }
            </ObjectButton>
          </ListItem>
        )}
      </List>
    </SyncStatus>
  );
};
