import { useMemo } from "react";

import { Assignment } from "src/backend/api/core.schemas";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const useCalculateTotals = (assignments: Assignment[]) => {
  const { isSegel } = useImmutableUserData();
  return useMemo(() => {
    if (!isSegel) return { exerciseAverages: {}, userTotals: {} };
    const exerciseTotal: Record<
      number,
      {
        totalTime: number;
        count: number;
      }
    > = {};
    const userTotal: Record<number, number> = {};

    assignments.forEach(({ work_time, user, exercise }) => {
      // Accumulate exercise data
      if (!(exercise in exerciseTotal)) {
        exerciseTotal[exercise] = { totalTime: 0, count: 0 };
      }
      exerciseTotal[exercise].totalTime += work_time;
      exerciseTotal[exercise].count += 1;

      // Accumulate user data
      if (!userTotal[user]) {
        userTotal[user] = 0;
      }
      userTotal[user] += work_time;
    });

    // Map to calculate average times
    const exerciseAverages = Object.entries(exerciseTotal).reduce<
      Record<number, number>
    >((acc, [exercise, { totalTime, count }]) => {
      acc[Number(exercise)] = totalTime / count;
      return acc;
    }, {});
    return { exerciseAverages, userTotals: userTotal };
  }, [assignments, isSegel]);
};
