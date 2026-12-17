import Breadcrumbs from "@mui/material/Breadcrumbs";
import { useEffect, useMemo } from "react";

import {
  useCourseExercisesListSuspense,
  useCourseModulesListSuspense,
  useCourseSubjectsListSuspense,
} from "src/backend/api/core";
import { ObjectSelect } from "src/components/ObjectSelect";

export interface CourseObject {
  exercise: number | null;
  module: number | null;
  subject: number | null;
  name: string;
}

const useCourseObjects = () => {
  const { data: subjects } = useCourseSubjectsListSuspense();

  const { data: modules } = useCourseModulesListSuspense();

  const { data: exercises } = useCourseExercisesListSuspense();

  return useMemo(
    () =>
      subjects.reduce<CourseObject[]>(
        (parsedSubjects, s) => [
          ...parsedSubjects,
          {
            subject: s.id,
            module: null,
            exercise: null,
            name: `${s.symbol}. ${s.name}`,
          },
          ...modules
            .filter((m) => m.parent_subject == s.id)
            .reduce<CourseObject[]>(
              (parsedModules, m) => [
                ...parsedModules,
                {
                  subject: null,
                  module: m.id,
                  exercise: null,
                  name: `${s.symbol}. ${s.name} / ${m.order} - ${m.name}`,
                },
                ...exercises
                  .filter((e) => e.parent_module == m.id)
                  .map((e) => ({
                    subject: null,
                    module: null,
                    exercise: e.id,
                    name: `${s.symbol}. ${s.name} / ${m.order} - ${m.name} / ${e.order} - ${e.name}`,
                  })),
              ],
              [],
            ),
        ],
        [],
      ),
    [exercises, modules, subjects],
  );
};

export const CourseObjectFilter = ({
  value,
  setValue,
}: {
  value: CourseObject | null;
  setValue: (object: CourseObject | null) => void;
}) => {
  const courseObjects = useCourseObjects();

  useEffect(() => {
    if (value && !value.name) {
      setValue(
        courseObjects.find(
          (o) =>
            o.exercise == value.exercise &&
            o.module == value.module &&
            o.subject == value.subject,
        ) ?? null,
      );
    }
  }, [courseObjects, setValue, value]);

  return (
    <ObjectSelect
      objects={courseObjects}
      objectToString={(option) => option.name}
      customRender={(item) => (
        <Breadcrumbs dir="auto">
          {item.name.split("/").map((n: string) => (
            <span key={n} dir="auto">
              {n}
            </span>
          ))}
        </Breadcrumbs>
      )}
      label="Subject/Module/Exercise"
      name="course_object"
      value={value && !value.name ? null : value}
      setValue={setValue}
      getId={(object) =>
        `${object.exercise ?? ""}${object.module ?? ""}${object.subject ?? ""}`
      }
    />
  );
};
