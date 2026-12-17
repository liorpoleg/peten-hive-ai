import { useMemo } from "react";

import { useManagementUsersListSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { CourseUser } from "src/backend/api/core.schemas";
import { ObjectSelect, ObjectSelectValue } from "src/components/ObjectSelect";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const MentorFilter = <Multiple extends boolean | undefined = false>({
  value,
  setValue,
  label = "Mentor",
  multiple,
}: {
  value: ObjectSelectValue<CourseUser, Multiple>;
  setValue: (object: ObjectSelectValue<CourseUser, Multiple>) => void;
  label?: string;
  multiple?: Multiple;
}) => {
  const { id } = useImmutableUserData();

  const { data: mentors } = useManagementUsersListSuspense({
    clearance__in: [Clearance.Segel, Clearance.Admin],
  });

  const sortedMentors = useMemo(
    () => [
      ...mentors.filter((mentor) => mentor.id == id),
      ...mentors.filter((mentor) => mentor.id != id),
    ],
    [mentors, id],
  );

  return (
    <ObjectSelect
      objects={sortedMentors}
      objectToString={(option) => option.display_name}
      value={value}
      setValue={setValue}
      name="mentor"
      label={label}
      multiple={multiple}
      customRender={(mentor) =>
        id == mentor.id ? <b>{mentor.display_name}</b> : mentor.display_name
      }
    />
  );
};

export const MentorIdFilter = ({
  value,
  setValue,
  label,
}: {
  value: number[] | null;
  setValue: (object: number[] | null) => void;
  label?: string;
}) => {
  const { data: mentors } = useManagementUsersListSuspense({
    clearance__in: [Clearance.Segel, Clearance.Admin],
  });

  const objectValue = mentors.filter((s) => value?.includes(s.id));

  return (
    <MentorFilter
      value={objectValue}
      setValue={(value) => {
        setValue(value.map((mentor) => mentor.id));
      }}
      label={label}
      multiple
    />
  );
};
