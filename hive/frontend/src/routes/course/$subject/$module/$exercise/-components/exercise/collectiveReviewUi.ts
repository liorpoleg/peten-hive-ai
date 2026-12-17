import {
  CollectiveRubricGrade,
  CollectiveSubmissionGrade,
} from "src/backend/api/hiveAI";

export const collectiveScoreChanged = (grade: CollectiveRubricGrade) => {
  const proposed = Number(grade.content);
  return (
    grade.absolute_score != null &&
    Number.isFinite(proposed) &&
    proposed !== grade.absolute_score
  );
};

export const collectiveSubmissionChanged = (submission: CollectiveSubmissionGrade) =>
  submission.rubrics.some(collectiveScoreChanged);

export const filterCollectiveResults = ({
  results,
  studentNames,
  studentFilter,
  rubricFilter,
}: {
  results: CollectiveSubmissionGrade[];
  studentNames: Map<number, string>;
  studentFilter: string;
  rubricFilter: string;
}) => {
  const query = studentFilter.trim().toLocaleLowerCase();
  return results.filter((result) => {
    const studentName =
      studentNames.get(result.hanich_id) ?? `Student #${result.hanich_id}`;
    const matchesStudent = !query || studentName.toLocaleLowerCase().includes(query);
    const matchesRubric =
      rubricFilter === "all" ||
      result.rubrics.some(({ field_id }) => String(field_id) === rubricFilter);
    return matchesStudent && matchesRubric;
  });
};
