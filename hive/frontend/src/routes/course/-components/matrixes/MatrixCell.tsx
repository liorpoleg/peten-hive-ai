import FlagIcon from "@mui/icons-material/Flag";
import TimerIcon from "@mui/icons-material/Timer";
import WarningIcon from "@mui/icons-material/Warning";
import Badge from "@mui/material/Badge";
import Box from "@mui/material/Box";
import BaseButton from "@mui/material/Button";
import { purple, red, green, orange, grey, lightBlue } from "@mui/material/colors";
import Stack from "@mui/material/Stack";
import { lighten, darken, useTheme } from "@mui/material/styles";
import TableCell from "@mui/material/TableCell";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { intervalToDuration } from "date-fns";
import { ReactNode } from "react";
import { useSelector } from "react-redux";

import {
  Assignment,
  AssignmentStatusEnum,
  CourseUser,
  Exercise,
} from "src/backend/api/core.schemas";
import { Button } from "src/components/Links";
import { formatTime } from "src/routes/course/-components/assignments/utils";
import { useDuration } from "src/routes/course/-components/exercises/duration";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { RootState } from "src/store";

import { getWaitingTime, UserOrder } from "./orderUsers";
import { useCurrentTime } from "./useCurrentTime";

const SlantedFraction = ({
  numerator,
  denominator,
}: {
  numerator: ReactNode;
  denominator: ReactNode;
}) => (
  <Box
    sx={{
      display: "flex",
      flexDirection: "row",
      alignItems: "flex-end", // Aligns the numerator and denominator at the bottom
      position: "relative",
      fontSize: "1rem",
      lineHeight: "1",
      verticalAlign: "middle",
    }}
  >
    <Typography
      sx={{
        position: "relative",
        zIndex: 1,
        transform: "translateY(-0.5em)",
      }}
    >
      {numerator}
    </Typography>
    <Box
      sx={{
        position: "absolute",
        top: "50%",
        left: "50%", // Center the line horizontally
        transform: "translate(-50%, -50%) rotate(-30deg)", // More slant and centered
        borderTop: "1px solid", // Line style
        width: "1.5em", // Width of the line, adjust as needed
        zIndex: 0, // Ensure the line is behind the text
      }}
    />
    <Typography
      sx={{
        position: "relative",
        zIndex: 1,
        transform: "translateY(0.5em)", // Adjust to position the denominator closer to the line
      }}
    >
      {denominator}
    </Typography>
  </Box>
);

const TimerTooltip = ({
  timer,
  work_time,
}: {
  timer: number;
  work_time: number;
}) => {
  const timedOut = work_time >= timer;
  const willTimeoutInTime = intervalToDuration({
    start: 0,
    end: (timer - work_time) * 1000,
  });
  const zeroPad = (num: number) => String(num).padStart(2, "0");
  const formatted = `${zeroPad(willTimeoutInTime.hours ?? 0)}:${zeroPad(
    willTimeoutInTime.minutes ?? 0,
  )}:${zeroPad(willTimeoutInTime.seconds ?? 0)}`;

  return (
    <Tooltip
      title={timedOut ? "Timer timed out!" : `Timer will ring in ${formatted}`}
    >
      <Box sx={{ color: timedOut ? red[700] : grey[700] }}>
        <TimerIcon fontSize="small" />
      </Box>
    </Tooltip>
  );
};

const CellBadge = ({
  children,
  assignment,
  user,
  isCurrent,
}: {
  children: ReactNode;
  assignment: Assignment;
  user: CourseUser;
  isCurrent: boolean;
}) => {
  const timer = useDuration(assignment.timer);

  return (
    <Badge
      badgeContent={
        "confirmed" in user && !user.confirmed && isCurrent ? (
          <Tooltip title="Assignment is not confirmed">
            <Box sx={{ color: orange[700] }}>
              <WarningIcon fontSize="small" />
            </Box>
          </Tooltip>
        ) : timer ? (
          <TimerTooltip timer={timer} work_time={assignment.work_time} />
        ) : assignment.flagged ? (
          <Tooltip title="Assignment is flagged">
            <Box sx={{ color: red[700] }}>
              <FlagIcon fontSize="small" />
            </Box>
          </Tooltip>
        ) : (
          0
        )
      }
      sx={{
        "& .MuiBadge-badge": {
          width: 30,
          height: 30,
          borderRadius: 15,
          backgroundColor: "rgba(0,0,0,0.8)",
          zIndex: 2,
        },
      }}
    >
      {children}
    </Badge>
  );
};

// Add helper to format waiting time
const formatWaitingTime = (waitingTime: number) => {
  const hours = Math.floor(waitingTime / (60 * 60));
  if (hours >= 24) {
    const daysWaiting = (hours / 24).toFixed(1);
    return `${daysWaiting} days`;
  }
  return formatTime(waitingTime);
};

const MatrixCellText = ({
  exercise,
  assignment,
  showUserInCell,
  user,
  isOverdue,
  isCurrent,
  userOrder,
  waitingTime,
  maxWaitingTime,
  minWaitingTime,
}: {
  exercise: Exercise;
  assignment: Assignment;
  user: CourseUser;
  showUserInCell?: boolean;
  isOverdue: boolean;
  isCurrent: boolean;
  userOrder: UserOrder;
  maxWaitingTime: number;
  waitingTime: number;
  minWaitingTime: number;
}) => {
  const { isSegel } = useImmutableUserData();

  const waitingTimeColor = waitingTime
    ? `rgb(255, ${
        255 -
        Math.floor(
          (255 * (waitingTime - minWaitingTime)) / (maxWaitingTime - minWaitingTime),
        )
      }, ${
        255 -
        Math.floor(
          (255 * (waitingTime - minWaitingTime)) / (maxWaitingTime - minWaitingTime),
        )
      })`
    : undefined;

  return (
    <Stack direction="row" alignItems="center" sx={{ lineHeight: "1.2em" }}>
      {showUserInCell ? (
        <Typography
          sx={{
            fontSize: "0.8em",
            display: "-webkit-box",
            WebkitBoxOrient: "vertical",
            WebkitLineClamp: "2",
            overflow: "hidden",
            textOverflow: "ellipsis",
            textAlign: "center",
          }}
        >
          {user.display_name}
        </Typography>
      ) : exercise.is_lecture ? (
        "--"
      ) : (
        <>
          <Box sx={{ display: "inline-block" }}>
            {isSegel && (
              <Box
                sx={{
                  ...(isOverdue && {
                    color: red[900],
                    ...(!isCurrent && {
                      textShadow: "0 0 5px white, 0 0 10px white",
                    }),
                  }),
                }}
              >
                {formatTime(assignment.work_time)}
              </Box>
            )}
            {userOrder === UserOrder.WaitingTime && waitingTime > 0 && (
              <Box
                sx={{
                  color: waitingTimeColor,
                  fontSize: "0.9em",
                }}
              >
                {formatWaitingTime(waitingTime)}
              </Box>
            )}
          </Box>
          <Box
            sx={{
              ...(isSegel || (userOrder === UserOrder.WaitingTime && waitingTime > 0)
                ? {
                    borderLeft: (theme) => `1px solid ${theme.palette.text.primary}`,
                    ml: 1,
                    pl: 1,
                  }
                : {}),
              display: "inline-block",
              height: "100%",
            }}
          >
            {assignment.manual_check_count == assignment.total_check_count ? (
              (assignment.total_check_count ?? 0)
            ) : (
              <SlantedFraction
                numerator={assignment.manual_check_count ?? 0}
                denominator={assignment.total_check_count ?? 0}
              />
            )}
          </Box>
        </>
      )}
    </Stack>
  );
};
const useAssignmentColor = (status: AssignmentStatusEnum) => {
  switch (status) {
    case AssignmentStatusEnum.Done:
      return green[700];
    case AssignmentStatusEnum.Redo:
      return red[700];
    case AssignmentStatusEnum.Work_In_Progress:
      return purple[500];
    case AssignmentStatusEnum.New:
      return lightBlue[700];
    case AssignmentStatusEnum.Submitted:
      return orange[700];
    case AssignmentStatusEnum.AutoChecked:
      return green[300];
    default:
      return "default";
  }
};

const useCellColor = (assignment: Assignment, user: CourseUser) => {
  const assignmentColor = useAssignmentColor(assignment.assignment_status);

  if (user.current_assignment == assignment.id) return "#191919";
  return assignmentColor;
};

const MatrixCellBase = ({
  assignment,
  user,
  currentNavigated,
  children,
  exercise,
  isCurrent,
  resetScroll = true,
}: {
  assignment: Assignment;
  user: CourseUser;
  currentNavigated: boolean;
  children?: ReactNode;
  exercise: Exercise;
  isCurrent: boolean;
  resetScroll?: boolean;
}) => {
  const theme = useTheme();

  const highlightAssignmentStatuses = useSelector(
    (state: RootState) => state.filters.assignmentStatuses,
  );

  const background = useCellColor(assignment, user);
  const assignmentColor = useAssignmentColor(assignment.assignment_status);
  const studentAssignmentColor = useAssignmentColor(
    assignment.student_assignment_status ?? assignment.assignment_status,
  );

  const currentNavigatedSize = currentNavigated ? 10 : 0;
  const currentNavigatedOffset = currentNavigated ? -currentNavigatedSize / 2 : 0;

  const currentAssignmentSize = isCurrent ? -6 : 0;
  const currentAssignmentOffset = currentAssignmentSize
    ? -currentAssignmentSize / 2
    : 0;

  const choosable =
    user.current_assignment_options.length > 1 &&
    user.current_assignment_options.includes(assignment.id);

  return (
    <Box
      sx={{
        position: "relative",
        transition: theme.transitions.create("opacity"),
        opacity: assignment.checker
          ? 0.075
          : highlightAssignmentStatuses.includes(assignment.assignment_status)
            ? 1
            : 0.5,
      }}
    >
      <Box
        sx={{
          width: theme.matrixSize,
          height: theme.matrixSize / 2,
        }}
      />
      {isCurrent && (
        <Box
          sx={{
            width: theme.matrixSize + currentNavigatedSize,
            height: theme.matrixSize / 2 + currentNavigatedSize,
            position: "absolute",
            top: currentNavigatedOffset,
            right: currentNavigatedOffset,
            borderRadius: "5px",
            background: `linear-gradient(to right, ${assignmentColor}, ${lighten(
              assignmentColor,
              0.4,
            )})`,
            transition: "all 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms",
          }}
        />
      )}
      <Box
        sx={{
          position: "absolute",
          top: currentAssignmentOffset + currentNavigatedOffset,
          right: currentAssignmentOffset + currentNavigatedOffset,
          width: theme.matrixSize + currentNavigatedSize + currentAssignmentSize,
          height:
            theme.matrixSize / 2 + currentNavigatedSize + currentAssignmentSize,
          transition: "all 250ms cubic-bezier(0.4, 0, 0.2, 1) 0ms",
        }}
      >
        <Button
          to="/course/$subject/$module/$exercise"
          params={{
            subject: exercise.parent_subject,
            module: exercise.parent_module,
            exercise: exercise.id,
          }}
          resetScroll={resetScroll}
          disabled={exercise.is_lecture}
          hash={currentNavigated ? undefined : user.id.toString()}
          sx={{
            border: choosable ? `2px solid ${theme.palette.info.main}` : undefined,
            background,
            width: "100%",
            height: "100%",
            color: theme.palette.text.primary,
            zIndex: 1,
            p: 0,
            "&:hover": {
              background: darken(background, 0.5),
            },
            "&:hover .student-assignment-color": {
              background: darken(studentAssignmentColor, 0.5),
            },
            position: "relative",
            overflow: "hidden",
          }}
        >
          {children}
          {studentAssignmentColor != assignmentColor && (
            <Box
              sx={{
                transition: theme.transitions.create("background"),
                position: "absolute",
                left: 0,
                background: studentAssignmentColor,
                width: 5,
                height: "100%",
                zIndex: -1,
              }}
              className="student-assignment-color"
            />
          )}
        </Button>
      </Box>
    </Box>
  );
};

const useAssignmentTitle = (
  isCurrent: boolean,
  isOverdue: boolean,
  assignment: Assignment,
  user: CourseUser,
  showWaitTime: boolean,
  waitingTime: number,
) => {
  const waiting =
    showWaitTime && waitingTime > 0
      ? `Waiting ${formatWaitingTime(waitingTime)} for review`
      : "";
  const choice =
    user.current_assignment_options.length > 1 &&
    user.current_assignment_options.includes(assignment.id) &&
    "Choosable";

  const current =
    isCurrent &&
    `${
      "confirmed" in user ? (user.confirmed ? "Confirmed " : "Unconfirmed ") : ""
    }Current Assignment`;

  const overdue = isOverdue && "Overdue";
  const checker =
    assignment.checker &&
    `Under Review By ${assignment.checker_first_name} ${assignment.checker_last_name}`;
  const student_status =
    assignment.student_assignment_status &&
    assignment.student_assignment_status != assignment.assignment_status
      ? ` (Hanich sees ${assignment.student_assignment_status})`
      : "";
  const status = `${assignment.assignment_status}${student_status}`;

  const checked = assignment.total_check_count
    ? assignment.total_check_count == assignment.manual_check_count
      ? `${assignment.total_check_count} Human Checks`
      : `${assignment.manual_check_count ?? 0} Human Checks and ${assignment.total_check_count - (assignment.manual_check_count ?? 0)} AutoChecks`
    : "";

  return [waiting, choice, status, current, overdue, checked, checker]
    .filter((u) => !!u)
    .join(", ");
};

const EnabledMatrixCell = ({
  assignment,
  user,
  exercise,
  resetScroll,
  showUserInCell = false,
  currentNavigated = false,
  userOrder,
  maxWaitingTime,
  minWaitingTime,
}: {
  assignment: Assignment;
  user: CourseUser;
  exercise: Exercise;
  showUserInCell?: boolean;
  currentNavigated?: boolean;
  resetScroll?: boolean;
  userOrder: UserOrder;
  maxWaitingTime: number;
  minWaitingTime: number;
}) => {
  const currentTime = useCurrentTime();
  const isCurrent = user.current_assignment == assignment.id;

  const waitingTime = getWaitingTime(currentTime, assignment);
  const exerciseDuration = useDuration(exercise.expected_duration);
  const isOverdue = exerciseDuration
    ? assignment.work_time > exerciseDuration
    : false;

  const title = useAssignmentTitle(
    isCurrent,
    isOverdue,
    assignment,
    user,
    userOrder == UserOrder.WaitingTime,
    waitingTime,
  );

  return (
    <CellBadge assignment={assignment} user={user} isCurrent={isCurrent}>
      <Tooltip title={exercise.is_lecture ? "" : title}>
        <Box>
          <MatrixCellBase
            exercise={exercise}
            user={user}
            currentNavigated={currentNavigated}
            assignment={assignment}
            isCurrent={isCurrent}
            resetScroll={resetScroll}
          >
            <MatrixCellText
              assignment={assignment}
              user={user}
              showUserInCell={showUserInCell}
              isOverdue={isOverdue}
              isCurrent={isCurrent}
              exercise={exercise}
              userOrder={userOrder}
              maxWaitingTime={maxWaitingTime}
              waitingTime={waitingTime}
              minWaitingTime={minWaitingTime}
            />
          </MatrixCellBase>
        </Box>
      </Tooltip>
    </CellBadge>
  );
};

export const MatrixCell = ({
  assignment,
  user,
  exercise,
  showUserInCell = false,
  currentNavigated = false,
  resetScroll,
  userOrder,
  maxWaitingTime,
  minWaitingTime,
}: {
  assignment?: Assignment;
  user: CourseUser;
  exercise: Exercise;
  showUserInCell?: boolean;
  currentNavigated?: boolean;
  resetScroll?: boolean;
  userOrder: UserOrder;
  maxWaitingTime: number;
  minWaitingTime: number;
}) => {
  const theme = useTheme();
  return (
    <TableCell
      key={user.id}
      align="center"
      sx={{
        py: 0.5,
        px: 0.5,
      }}
    >
      {assignment ? (
        <EnabledMatrixCell
          assignment={assignment}
          user={user}
          exercise={exercise}
          currentNavigated={currentNavigated}
          showUserInCell={showUserInCell}
          resetScroll={resetScroll}
          userOrder={userOrder}
          maxWaitingTime={maxWaitingTime}
          minWaitingTime={minWaitingTime}
        />
      ) : (
        <BaseButton
          disabled
          sx={{
            background: "#0e0e0e",
            width: theme.matrixSize,
            height: theme.matrixSize / 2,
            minWidth: theme.matrixSize,
            minHeight: theme.matrixSize / 2,
            padding: 0,
          }}
        />
      )}
    </TableCell>
  );
};
