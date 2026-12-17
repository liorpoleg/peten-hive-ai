import { useQueryClient } from "@tanstack/react-query";

import {
  useManagementUsersDestroy,
  useManagementUsersPartialUpdate,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import { CourseUser } from "src/backend/api/core.schemas";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { UserMentorForm } from "./UserMentorForm";

export const UserMentorEdit = ({ id, ...props }: ObjectEditParams<CourseUser>) => {
  const queryClient = useQueryClient();
  const updateMutation = useManagementUsersPartialUpdate({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({
          queryKey: ["api", "core", "management", "users"],
        });
      },
    },
  });
  const destroyMutation = useManagementUsersDestroy();

  const { data } = useManagementUsersRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[
        ["api", "core", "queues"],
        ["api", "core", "management", "users"],
      ]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={UserMentorForm}
      extra={undefined}
      updateButtonLabel="Apply"
      {...props}
    />
  );
};
