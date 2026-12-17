import { useMemo } from "react";

import {
  CourseUser,
  Assignment,
  Exercise,
  AssignmentStatusEnum,
} from "src/backend/api/core.schemas";

import { useCurrentTime } from "./useCurrentTime";

export enum UserOrder {
  Number = 1,
  Progress,
  ProgressReversed,
  Random,
  WaitingTime,
}

const assignmentToStatusCode = (assignment?: Assignment) => {
  switch (assignment?.assignment_status) {
    case AssignmentStatusEnum.New:
      return 1;
    case AssignmentStatusEnum.Work_In_Progress:
      return 2;
    case AssignmentStatusEnum.Submitted:
      return 3;
    case AssignmentStatusEnum.Redo:
      return 4;
    case AssignmentStatusEnum.AutoChecked:
      return 5;
    case AssignmentStatusEnum.Done:
      return 6;
    default:
      return 0;
  }
};

// Update getWaitingTime to accept current time
export const getWaitingTime = (currentTime: number, assignment?: Assignment) => {
  if (
    !assignment?.last_staff_updated ||
    (assignment.assignment_status !== AssignmentStatusEnum.Submitted &&
      assignment.assignment_status !== AssignmentStatusEnum.AutoChecked)
  ) {
    return 0;
  }
  return (currentTime - new Date(assignment.last_staff_updated).getTime()) / 1000;
};

export const useOrderUsers = (
  users: CourseUser[],
  assignments: Assignment[],
  exercises: Exercise[],
  direction: UserOrder,
) => {
  const currentTime = useCurrentTime();
  return useMemo(() => {
    const usersCopy = [...users];

    const waitingTimes = Object.fromEntries(
      users.map((u) => [
        u.id,
        Math.max(
          ...assignments
            .filter((a) => a.user === u.id)
            .map((a) => getWaitingTime(currentTime, a)),
        ),
      ]),
    );

    const reversedExercises = [...exercises].reverse();
    // Create a progress string for each user which describes the status of assignments for each user
    // to allow sorting by progress
    const progressStrings = Object.fromEntries(
      users.map((u) => [
        u.id,
        reversedExercises
          .map((e) =>
            assignmentToStatusCode(
              assignments.find((a) => a.user === u.id && a.exercise === e.id),
            ),
          )
          .join(""),
      ]),
    );

    switch (direction) {
      case UserOrder.Number:
        // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
        return usersCopy.sort((a, b) => a.number! - b.number!);

      case UserOrder.Progress:
        return usersCopy.sort((a, b) =>
          progressStrings[b.id].localeCompare(progressStrings[a.id]),
        );

      case UserOrder.ProgressReversed:
        return usersCopy.sort((a, b) =>
          progressStrings[a.id].localeCompare(progressStrings[b.id]),
        );

      case UserOrder.Random:
        return usersCopy.sort(() => Math.random() - 0.5);

      case UserOrder.WaitingTime:
        return usersCopy.sort((a, b) => waitingTimes[b.id] - waitingTimes[a.id]);

      default:
        return usersCopy;
    }
  }, [users, assignments, exercises, direction, currentTime]);
};
