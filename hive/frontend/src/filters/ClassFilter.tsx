import { useSelector } from "react-redux";

import { useManagementClassesListSuspense } from "src/backend/api/core";
import { Class } from "src/backend/api/core.schemas";
import { ObjectSelect, ObjectSelectProps } from "src/components/ObjectSelect";
import { ClassTitle } from "src/routes/mentor/-components/ClassTitle";
import { RootState } from "src/store";

export const ClassSelect = <Multiple extends boolean | undefined = false>({
  ...props
}: Omit<ObjectSelectProps<Class, Multiple>, "objectToString" | "customRender">) => (
  <ObjectSelect<Class, Multiple>
    objectToString={(option) => option.display_name}
    customRender={(classroom) => <ClassTitle classroom={classroom} />}
    {...props}
  />
);

export const ClassIdFilter = ({
  value,
  setValue,
}: {
  value: number[];
  setValue: (object: number[]) => void;
}) => {
  const userProgramIds = useSelector(
    (state: RootState) => state.filters.userProgramIds,
  );

  const { data: classrooms } = useManagementClassesListSuspense({
    program__id__in: userProgramIds,
  });

  return (
    <ClassSelect
      objects={classrooms}
      value={classrooms.filter((classroom) => value.includes(classroom.id))}
      setValue={(value) => {
        setValue(value.map((classroom) => classroom.id));
      }}
      name="classes"
      label="Classes"
      multiple
    />
  );
};

export const SpecificClassIdFilter = ({
  value,
  setValue,
  groupIds,
}: {
  value: number[];
  setValue: (object: number[]) => void;
  groupIds: number[];
}) => {
  const { data: classrooms } = useManagementClassesListSuspense({
    id__in: groupIds,
  });

  return (
    <ClassSelect
      objects={classrooms}
      value={classrooms.filter((classroom) => value.includes(classroom.id))}
      setValue={(value) => {
        setValue(value.map((classroom) => classroom.id));
      }}
      name="classes"
      label="Filter Classes"
      multiple
    />
  );
};
