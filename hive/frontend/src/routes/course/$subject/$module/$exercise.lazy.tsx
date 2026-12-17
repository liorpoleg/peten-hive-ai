import CampaignIcon from "@mui/icons-material/Campaign";
import Box from "@mui/material/Box";
import Checkbox from "@mui/material/Checkbox";
import Chip from "@mui/material/Chip";
import Divider from "@mui/material/Divider";
import FormControlLabel from "@mui/material/FormControlLabel";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useQueryClient } from "@tanstack/react-query";
import {
  Outlet,
  createLazyFileRoute,
  useNavigate,
  useRouterState,
} from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { useSelector } from "react-redux";

import {
  useAssignmentsListSuspense,
  useCourseExercisesListSuspense,
  useCourseExercisesRetrieveSuspense,
  useManagementUsersListSuspense,
} from "src/backend/api/core";
import {
  Exercise,
  Assignment as AssignmentType,
  HelpTypeEnum,
} from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { ExerciseEdit } from "src/backend/forms/Exercise";
import { StudentNotificationCreate } from "src/backend/forms/StudentNotification";
import { Boundary } from "src/components/Boundary";
import { Markdown } from "src/components/Markdown";
import { TitleStack } from "src/components/TitleStack";
import { ClassIdFilter } from "src/filters/ClassFilter";
import { HelpList } from "src/routes/(help)/help/-components/HelpList";
import { CopyPath } from "src/routes/course/-components/CopyPath";
import { SyncStatus } from "src/routes/course/-components/layout/SyncStatus";
import { FilterableMatrix } from "src/routes/course/-components/matrixes/FilterableMatrix";
import {
  useImmutableUserData,
  useAllUserData,
} from "src/routes/login/-components/hooks";
import { RootState } from "src/store";
import { getTitle } from "src/utils/getTitle";
import { parseOptionalInt } from "src/utils/parseInt";

import { Assignment } from "./$exercise/-components/assignment/Assignment";
import { AssignmentButtons } from "./$exercise/-components/assignment/AssignmentButtons";
import { AssignmentStatus } from "./$exercise/-components/assignment/AssignmentStatus";
import { CollectiveAutoCheckButton } from "./$exercise/-components/exercise/CollectiveAutoCheckButton";
import { ExerciseButtons } from "./$exercise/-components/exercise/ExerciseButtons";
import { ExerciseTags } from "./$exercise/-components/exercise/ExerciseTags";
import { Fields } from "./$exercise/-components/exercise/Fields";

const ExerciseMatrix = ({
  id,
  exercise,
  assignments,
}: {
  id: number | undefined;
  exercise: Exercise;
  assignments: AssignmentType[];
}) => (
  <>
    <Typography variant="h4">Users</Typography>
    {assignments.length > 0 ? (
      <FilterableMatrix
        currentUser={id ?? 0}
        exerciseId={exercise.id}
        showUserInCell
        hideUser
        hideExercise
        resetScroll={false}
        alwaysExpanded
        notOrientable
      />
    ) : (
      <Typography variant="caption" sx={{ opacity: 0.5 }}>
        No users have been assigned this{" "}
        {exercise.is_lecture ? "lecture" : "exercise"} yet
      </Typography>
    )}
  </>
);

const CheckersBrief = ({
  currentAssignment,
}: {
  currentAssignment: AssignmentType;
}) => {
  const userProgramIds = useSelector(
    (state: RootState) => state.filters.userProgramIds,
  );
  const userClassIds = useSelector((state: RootState) => state.filters.userClassIds);
  const userMentorId = useSelector((state: RootState) => state.filters.userMentorId);

  const { data: users } = useManagementUsersListSuspense(
    {
      ...(userProgramIds.length > 0 ? { program__id__in: userProgramIds } : {}),
      ...(userClassIds.length > 0 ? { classes__id__in: userClassIds } : {}),
      ...(userMentorId ? { mentor__id: userMentorId } : {}),
    },
    {
      query: {
        refetchInterval: 10000,
      },
    },
  );

  const currentUser = users.find((student) => student.id == currentAssignment.user);

  if (!currentUser) return;
  return (
    <Markdown
      sx={{
        mt: 1,
      }}
    >
      {currentUser.checkers_brief ?? ""}
    </Markdown>
  );
};
const ExercisePage = () => {
  const userId = useRouterState({ select: (state) => state.location.hash });
  const navigate = useNavigate();
  const {
    subject: currentSubject,
    module: currentModule,
    exercise: currentExercise,
  } = Route.useParams();

  const { isHanich, isChecker, isSegel, id: sessionId } = useImmutableUserData();

  const { data: exercise } = useCourseExercisesRetrieveSuspense(currentExercise);

  const { data: exercises } = useCourseExercisesListSuspense({
    parent_module__id: currentModule,
  });
  const me = useAllUserData("current_assignment");

  const { data: assignments } = useAssignmentsListSuspense(
    {
      exercise__id: currentExercise,
    },
    { query: { refetchInterval: 10000 } },
  );

  const id = isHanich ? sessionId : parseOptionalInt(userId);

  const currentAssignment = id
    ? assignments.find((assignment) => assignment.user == id)
    : undefined;

  const queryClient = useQueryClient();

  const [currentlyAssigned, setCurrentlyAssigned] = useState(true);
  const [selectedClasses, setSelectedClasses] = useState<number[]>([]);

  const exerciseTitle = `${exercise.parent_module_order} - ${exercise.parent_module_name} / ${exercise.order} - ${exercise.name}`;

  useEffect(() => {
    document.title = getTitle(exercise.name);
  }, [exercise.name]);

  return (
    <>
      <Outlet />
      <TitleStack justifyContent="space-between">
        <TitleStack justifyContent="left">
          <Typography variant="h3">
            {isChecker && `${exercise.order} -`} {exercise.name}
          </Typography>

          {!exercise.is_lecture && !isChecker && currentAssignment && (
            <>
              {me.current_assignment == currentAssignment.id && (
                <Chip
                  label="Current Exercise"
                  color="primary"
                  sx={{ fontWeight: "bold" }}
                />
              )}
              <AssignmentStatus assignmentId={currentAssignment.id} />
            </>
          )}
          {isChecker && <ExerciseTags tagNames={exercise.tags} />}
          {isSegel && (
            <ObjectButton
              edit
              icon
              name={exercise.is_lecture ? "Lecture" : "Exercise"}
            >
              {(closeCallback) =>
                currentModule && (
                  <ExerciseEdit
                    parentModule={currentModule}
                    id={currentExercise}
                    onDestroy={() => {
                      closeCallback();
                      navigate({
                        to: "/course/$subject/$module",
                        params: {
                          subject: currentSubject,
                          module: currentModule,
                        },
                        replace: true,
                      });
                      queryClient.cancelQueries({
                        queryKey: [
                          "api",
                          "core",
                          "course",
                          "exercises",
                          { parent_module__id: currentModule },
                        ],
                      });
                      queryClient.setQueryData(
                        [
                          "api",
                          "core",
                          "course",
                          "exercises",
                          { parent_module__id: currentModule },
                        ],
                        [...exercises.filter((e) => e.id != exercise.id)],
                      );
                    }}
                    onCancel={closeCallback}
                    onUpdate={(data) => {
                      closeCallback();
                      if (
                        data.parent_module != currentModule ||
                        data.parent_subject != currentSubject
                      ) {
                        setTimeout(
                          () =>
                            navigate({
                              to: "/course/$subject/$module/$exercise",
                              params: {
                                subject: data.parent_subject,
                                module: data.parent_module,
                                exercise: data.id,
                              },
                              replace: true,
                            }),
                          100,
                        );
                      }
                    }}
                  />
                )
              }
            </ObjectButton>
          )}
          {isSegel && <CopyPath path={exercise.segel_path} />}
          {isSegel && !exercise.is_lecture && (
            <CollectiveAutoCheckButton
              exerciseId={exercise.id}
              assignments={assignments}
            />
          )}
          {isSegel && !exercise.is_lecture && (
            <ObjectButton
              edit={false}
              icon
              name="Notify Students"
              customTitle="Notify Students"
              customIcon={<CampaignIcon />}
              minWidth={60}
            >
              {(closeCallback) => (
                <>
                  <Typography variant="subtitle1">
                    Send a comment to students currently / ever assigned this
                    exercise.
                  </Typography>
                  <Divider sx={{ mx: "-24px", my: 3 }} />
                  <Box sx={{ display: "flex", gap: 2, alignItems: "center" }}>
                    <FormControlLabel
                      sx={{ whiteSpace: "nowrap" }}
                      control={
                        <Checkbox
                          checked={currentlyAssigned}
                          onChange={(e) => {
                            setCurrentlyAssigned(e.target.checked);
                          }}
                        />
                      }
                      label="Only currently assigned students"
                    />
                    <ClassIdFilter
                      value={selectedClasses}
                      setValue={setSelectedClasses}
                    />
                  </Box>
                  <Box sx={{ m: 2 }} />
                  <StudentNotificationCreate
                    exercise={exercise.id}
                    currentlyAssigned={currentlyAssigned}
                    classes={selectedClasses}
                    onCreate={closeCallback}
                    onCancel={closeCallback}
                  />
                </>
              )}
            </ObjectButton>
          )}
        </TitleStack>
        <ExerciseButtons exercise={exercise} assignment={currentAssignment} />
      </TitleStack>
      <SyncStatus courseObject={exercise}>
        <Box sx={{ m: 2 }} />
        {isSegel && exercise.segel_brief && (
          <>
            <Typography variant="h4">Brief</Typography>
            <Markdown>{exercise.segel_brief}</Markdown>
            <Box sx={{ m: 2 }} />
          </>
        )}
        {isSegel && !exercise.is_lecture && (
          <>
            <Fields exerciseId={currentExercise} />
            <Box sx={{ m: 2 }} />
          </>
        )}

        {isChecker && (
          <>
            <ExerciseMatrix id={id} exercise={exercise} assignments={assignments} />
            <Box sx={{ m: 2 }} />
          </>
        )}
        <Boundary>
          <HelpList
            exercise={currentExercise}
            lecture={exercise.is_lecture}
            user={id ? [id] : undefined}
            type={[HelpTypeEnum.Exercise]}
            expandedByDefault
          />
        </Boundary>
        <Box sx={{ m: 2 }} />
        {!exercise.is_lecture && id && currentAssignment && (
          <Boundary>
            <Box>
              <Typography variant="h4">Assignment</Typography>
              {isChecker && (
                <Box
                  sx={{
                    position: "sticky",
                    top: (theme) => theme.navBarHeight + theme.subjectBarHeight - 1,
                    left: "0",
                    zIndex: 100,
                    py: 1,
                    backgroundColor: (theme) => theme.palette.background.paper,
                    boxShadow: (theme) =>
                      `0px 15px 10px -15px ${theme.palette.background.paper}`,
                  }}
                >
                  <TitleStack flexWrap="wrap">
                    <Typography variant="h6">{exerciseTitle}</Typography>

                    <AssignmentStatus assignmentId={currentAssignment.id} />
                    <Stack
                      direction="row"
                      spacing={1}
                      alignItems="center"
                      flexWrap="wrap"
                    >
                      <AssignmentButtons
                        assignmentId={currentAssignment.id}
                        onDestroy={() => {
                          navigate({
                            to: "/course/$subject/$module/$exercise",
                            params: {
                              subject: currentSubject,
                              module: currentModule,
                              exercise: currentExercise,
                            },
                            replace: true,
                          });
                          queryClient.cancelQueries({
                            queryKey: ["api", "core", "assignments"],
                          });
                          queryClient.setQueriesData(
                            {
                              queryKey: ["api", "core", "assignments"],
                            },
                            (assignments: AssignmentType[] | undefined) =>
                              assignments?.filter(
                                (assignment) =>
                                  assignment.id != currentAssignment.id,
                              ),
                          );
                        }}
                      />
                    </Stack>
                  </TitleStack>
                  <CheckersBrief currentAssignment={currentAssignment} />
                </Box>
              )}
              <Assignment
                assignmentId={currentAssignment.id}
                exerciseId={currentExercise}
              />
            </Box>
          </Boundary>
        )}
      </SyncStatus>
    </>
  );
};

export const Route = createLazyFileRoute("/course/$subject/$module/$exercise")({
  component: ExercisePage,
});
