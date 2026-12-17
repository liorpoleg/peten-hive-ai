import Chip from "@mui/material/Chip";
import Tooltip from "@mui/material/Tooltip";

import {
  useAssignmentsRetrieveSuspense,
  useCourseExercisesRetrieveSuspense,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import { Link } from "src/components/Links";
import { StatusChip } from "src/components/StatusChip";
import { AssignmentStatusIcon } from "src/routes/course/-components/assignments/AssignmentStatusIcon";
import { formatTime } from "src/routes/course/-components/assignments/utils";
import { useDuration } from "src/routes/course/-components/exercises/duration";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const AssignmentStatus = ({ assignmentId }: { assignmentId: number }) => {
  const { data: assignment } = useAssignmentsRetrieveSuspense(assignmentId, {
    query: { refetchInterval: 10000 },
  });
  const { data: exercise } = useCourseExercisesRetrieveSuspense(assignment.exercise);

  const { data: user } = useManagementUsersRetrieveSuspense(assignment.user);
  const { isSegel, isChecker } = useImmutableUserData();

  const exerciseDuration = useDuration(exercise.expected_duration);
  const isOverdue = exerciseDuration
    ? assignment.work_time > exerciseDuration
    : false;
  return (
    <>
      {isSegel ? (
        <Link to="/mentor/students" search={{ id: user.id }} color="#fff">
          <Chip
            label={user.display_name}
            sx={{
              cursor: "pointer",
              "&:hover": { textDecoration: "underline" },
            }}
          />
        </Link>
      ) : (
        isChecker && <Chip label={user.display_name} />
      )}
      <StatusChip
        icon={<AssignmentStatusIcon status={assignment.assignment_status} />}
        label={assignment.assignment_status}
      />
      {assignment.student_assignment_status &&
        assignment.student_assignment_status != assignment.assignment_status && (
          <StatusChip
            icon={
              <AssignmentStatusIcon status={assignment.student_assignment_status} />
            }
            label={`Hanich sees ${assignment.student_assignment_status}`}
          />
        )}
      {isSegel && (
        <Tooltip
          title={
            exercise.expected_duration && isOverdue
              ? `Overdue! Expected Duration is ${exercise.expected_duration}`
              : ""
          }
        >
          <Chip
            label={formatTime(assignment.work_time)}
            color={isOverdue ? "error" : "default"}
          />
        </Tooltip>
      )}
    </>
  );
};
