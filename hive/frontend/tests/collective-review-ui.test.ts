import { describe, expect, test } from "vitest";

import { CollectiveSubmissionGrade } from "src/backend/api/hiveAI";
import {
  collectiveScoreChanged,
  collectiveSubmissionChanged,
  filterCollectiveResults,
} from "src/routes/course/$subject/$module/$exercise/-components/exercise/collectiveReviewUi";

const results: CollectiveSubmissionGrade[] = [
  {
    assignment_id: 10,
    hanich_id: 1,
    response_id: 100,
    key: "student-1",
    rubrics: [
      {
        field_id: 7,
        content: "4",
        absolute_score: 3,
        cohort_score: 5,
        explanation: "Clear evidence.",
      },
    ],
  },
  {
    assignment_id: 20,
    hanich_id: 2,
    response_id: 200,
    key: "student-2",
    rubrics: [
      {
        field_id: 8,
        content: "2",
        absolute_score: 2,
        cohort_score: 2,
        explanation: "Consistent evidence.",
      },
    ],
  },
];

describe("collective review UI helpers", () => {
  test("filters by a case-insensitive student name and rubric", () => {
    const filtered = filterCollectiveResults({
      results,
      studentNames: new Map([
        [1, "Ada Lovelace"],
        [2, "Grace Hopper"],
      ]),
      studentFilter: "  ADA ",
      rubricFilter: "7",
    });

    expect(filtered.map(({ assignment_id }) => assignment_id)).toEqual([10]);
  });

  test("recognises when cohort calibration changed the proposed score", () => {
    expect(collectiveScoreChanged(results[0].rubrics[0])).toBe(true);
    expect(collectiveScoreChanged(results[1].rubrics[0])).toBe(false);
  });

  test("flags every student according to whether any proposed score changed", () => {
    expect(collectiveSubmissionChanged(results[0])).toBe(true);
    expect(collectiveSubmissionChanged(results[1])).toBe(false);
  });
});
