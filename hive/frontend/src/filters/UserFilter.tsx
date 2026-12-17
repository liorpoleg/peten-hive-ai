import { useMemo } from "react";

import { CourseUser } from "src/backend/api/core.schemas";
import { ObjectSelect, ObjectSelectValue } from "src/components/ObjectSelect";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { useUsersFilteredByGlobalFilters } from "./useUsersFilteredByGlobalFilters";

export const UserFilter = <Multiple extends boolean | undefined = false>({
  value,
  setValue,
  label = "User",
  multiple,
  users,
}: {
  value: ObjectSelectValue<CourseUser, Multiple>;
  setValue: (object: ObjectSelectValue<CourseUser, Multiple>) => void;
  label?: string;
  multiple?: Multiple;
  users: CourseUser[];
}) => {
  const { id } = useImmutableUserData();

  const sortedUsers = useMemo(
    () =>
      users.sort((a, b) =>
        id == a.mentor && id != b.mentor
          ? -1
          : id != a.mentor && id == b.mentor
            ? 1
            : (a.number ?? 0) - (b.number ?? 0),
      ),
    [users, id],
  );

  return (
    <ObjectSelect
      objects={sortedUsers}
      objectToString={(option) => option.display_name}
      value={value}
      setValue={setValue}
      name="user"
      label={label}
      multiple={multiple}
      customRender={(u) =>
        id == u.mentor ? <b>{u.display_name}</b> : u.display_name
      }
    />
  );
};

export const UserIdFilter = ({
  value,
  setValue,
  label,
}: {
  value: number[] | null;
  setValue: (object: number[]) => void;
  label?: string;
}) => {
  const users = useUsersFilteredByGlobalFilters();

  const objectValue = value ? users.filter((s) => value.includes(s.id)) : [];

  return (
    <UserFilter
      value={objectValue}
      setValue={(value) => {
        setValue(value.map((user) => user.id));
      }}
      label={label}
      users={users}
      multiple
    />
  );
};
