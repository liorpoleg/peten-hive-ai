import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import { useTheme } from "@mui/material/styles";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import { ReactNode, useMemo } from "react";

import {
  Assignment,
  AssignmentStatusEnum,
  CourseUser,
  Exercise,
} from "src/backend/api/core.schemas";
import { useCurrentTime } from "src/routes/course/-components/matrixes/useCurrentTime";

import { MatrixCell } from "./MatrixCell";
import { UserOrder, getWaitingTime } from "./orderUsers";
import { MatrixOrientation } from "./orientation";
import { ExerciseCell, StudentCell } from "./TitleCells";
import { useCalculateTotals } from "./useCalculateTotals";

const MatrixTopRow = ({
  orientation,
  users,
  exercises,
  hideUser,
  hideSubject,
  hideModule,
  hideExercise,
  exerciseAverages,
  userTotals,
}: {
  orientation: MatrixOrientation;
  users: CourseUser[];
  exercises: Exercise[];
  hideUser?: boolean;
  hideSubject?: boolean;
  hideModule?: boolean;
  hideExercise?: boolean;
  exerciseAverages: Record<number, number>;
  userTotals: Record<number, number>;
}) => {
  if (orientation == MatrixOrientation.NORMAL) {
    return (
      !hideExercise &&
      exercises.map((exercise, i) => (
        <ExerciseCell
          // exercises isn't necessarily unique, so we use index
          // eslint-disable-next-line react/no-array-index-key
          key={i}
          orientation={orientation}
          exercise={exercise}
          hideSubject={hideSubject}
          hideModule={hideModule}
          hideUser={hideUser}
          average={exerciseAverages[exercise.id]}
        />
      ))
    );
  }

  return (
    !hideUser &&
    users.map((user) => (
      <StudentCell
        key={user.id}
        user={user}
        orientation={orientation}
        total={userTotals[user.id]}
      />
    ))
  );
};

const MatrixRow = ({ children }: { children: ReactNode }) => (
  <TableRow
    sx={{
      "& td, & th": { border: 0 },
      "&:nth-last-of-type(1)": {
        "& th": {
          borderRadius: (theme) => `0 0 0 ${theme.shape.borderRadius}px`,
        },
      },
    }}
  >
    {children}
  </TableRow>
);

const MatrixBody = ({
  orientation,
  users,
  assignments,
  exercises,
  hideUser,
  hideSubject,
  hideModule,
  hideExercise,
  currentUser,
  showUserInCell,
  resetScroll,
  userTotals,
  exerciseAverages,
  userOrder,
}: {
  orientation: MatrixOrientation;
  assignments: Assignment[];
  users: CourseUser[];
  exercises: Exercise[];
  hideUser?: boolean;
  hideSubject?: boolean;
  hideModule?: boolean;
  hideExercise?: boolean;
  currentUser?: number;
  showUserInCell?: boolean;
  resetScroll?: boolean;
  userTotals: Record<number, number>;
  exerciseAverages: Record<number, number>;
  userOrder: UserOrder;
}) => {
  const currentTime = useCurrentTime();

  // Calculate min and max waiting times for all relevant assignments
  const { minWaitingTime, maxWaitingTime } = useMemo(() => {
    if (userOrder !== UserOrder.WaitingTime)
      return { minWaitingTime: 0, maxWaitingTime: 0 };

    const waitingTimes = assignments
      .filter(
        (a) =>
          a.assignment_status === AssignmentStatusEnum.Submitted ||
          a.assignment_status === AssignmentStatusEnum.AutoChecked,
      )
      .map((a) => getWaitingTime(currentTime, a))
      .filter((time) => time > 0);

    if (waitingTimes.length === 0) return { minWaitingTime: 0, maxWaitingTime: 0 };

    return {
      minWaitingTime: Math.min(...waitingTimes),
      maxWaitingTime: Math.max(...waitingTimes),
    };
  }, [assignments, userOrder, currentTime]);

  if (orientation == MatrixOrientation.NORMAL) {
    return (
      <>
        {users.map((user) => (
          <MatrixRow key={user.id}>
            {!hideUser && (
              <StudentCell
                user={user}
                orientation={orientation}
                total={userTotals[user.id]}
              />
            )}
            {exercises.map((exercise, j) => {
              const assignment = assignments.find(
                (assignment) =>
                  assignment.user == user.id && assignment.exercise == exercise.id,
              );
              return (
                <MatrixCell
                  // exercises isn't necessarily unique, so we use index
                  // eslint-disable-next-line react/no-array-index-key
                  key={`${user.id}-${j}`}
                  assignment={assignment}
                  user={user}
                  exercise={exercise}
                  currentNavigated={currentUser == user.id}
                  showUserInCell={showUserInCell}
                  resetScroll={resetScroll}
                  userOrder={userOrder}
                  minWaitingTime={minWaitingTime}
                  maxWaitingTime={maxWaitingTime}
                />
              );
            })}
          </MatrixRow>
        ))}
      </>
    );
  }

  return (
    <>
      {exercises.map((exercise, i) => (
        // exercises isn't necessarily unique, so we use index
        // eslint-disable-next-line react/no-array-index-key
        <MatrixRow key={i}>
          {!hideExercise && (
            <ExerciseCell
              orientation={orientation}
              exercise={exercise}
              hideSubject={hideSubject}
              hideModule={hideModule}
              hideUser={hideUser}
              average={exerciseAverages[exercise.id]}
            />
          )}
          {users.map((user) => {
            const assignment = assignments.find(
              (assignment) =>
                assignment.user == user.id && assignment.exercise == exercise.id,
            );
            return (
              <MatrixCell
                // exercises isn't necessarily unique, so we use index
                // eslint-disable-next-line react/no-array-index-key
                key={`${i}-${user.id}`}
                assignment={assignment}
                user={user}
                exercise={exercise}
                currentNavigated={currentUser == user.id}
                showUserInCell={showUserInCell}
                resetScroll={resetScroll}
                userOrder={userOrder}
                minWaitingTime={minWaitingTime}
                maxWaitingTime={maxWaitingTime}
              />
            );
          })}
        </MatrixRow>
      ))}
    </>
  );
};

export interface MatrixProps {
  users: CourseUser[];
  assignments: Assignment[];
  exercises: Exercise[];
  hideUser?: boolean;
  hideSubject?: boolean;
  hideModule?: boolean;
  hideExercise?: boolean;
  orientation?: MatrixOrientation;
  currentUser?: number;
  showUserInCell?: boolean;
  resetScroll?: boolean;
  userOrder?: UserOrder;
}

export const Matrix = ({
  users,
  assignments,
  exercises,
  hideUser = false,
  hideSubject = false,
  hideModule = false,
  hideExercise = false,
  orientation = MatrixOrientation.NORMAL,
  showUserInCell = false,
  currentUser,
  resetScroll,
  userOrder = UserOrder.Number,
}: MatrixProps) => {
  const theme = useTheme();

  const { exerciseAverages, userTotals } = useCalculateTotals(assignments);

  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        alignItems: "flex-start",
      }}
    >
      <TableContainer
        component={Paper}
        sx={{
          ...(hideExercise ? {} : { background: "none" }),
          overflowX: "auto",
          maxWidth: "100%",
          width: "auto",
          maxHeight: `calc(90vh - ${theme.navBarHeight}px - ${theme.subjectBarHeight}px)`,
          scrollBehavior: "smooth",
        }}
      >
        <Table sx={{ width: "auto", borderCollapse: "separate" }}>
          <TableHead
            sx={{
              position: "sticky",
              top: 0,
              left: "0",
              zIndex: 100,
              background: (theme) => theme.palette.grey[900],
            }}
          >
            <TableRow>
              {!hideUser && (
                <TableCell
                  sx={{
                    borderRadius: (theme) => `${theme.shape.borderRadius}px 0 0 0`,
                    padding: "0",
                    margin: "0",
                    textAlign: "left",
                    verticalAlign: "top",
                    overflow: "hidden",
                    border: "none",
                  }}
                />
              )}
              <MatrixTopRow
                orientation={orientation}
                users={users}
                exercises={exercises}
                hideUser={hideUser}
                hideSubject={hideSubject}
                hideModule={hideModule}
                hideExercise={hideExercise}
                exerciseAverages={exerciseAverages}
                userTotals={userTotals}
              />
            </TableRow>
          </TableHead>
          <TableBody
            sx={{
              ...(hideExercise && {
                "& td, & th": { border: 0, py: 2.5, px: 1.5 },
                "& td:first-of-type": { pl: 2.5 },
                "& td:last-child": { pr: 2.5 },
              }),
            }}
          >
            <MatrixBody
              orientation={orientation}
              assignments={assignments}
              users={users}
              exercises={exercises}
              hideUser={hideUser}
              hideSubject={hideSubject}
              hideModule={hideModule}
              hideExercise={hideExercise}
              currentUser={currentUser}
              showUserInCell={showUserInCell}
              resetScroll={resetScroll}
              userTotals={userTotals}
              exerciseAverages={exerciseAverages}
              userOrder={userOrder}
            />
          </TableBody>
        </Table>
      </TableContainer>
    </Box>
  );
};
