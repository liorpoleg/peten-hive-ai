import {
  useManagementUsersCreate,
  useManagementUsersDestroy,
  useManagementUsersPartialUpdate,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { CourseUser, GenderEnum, StatusEnum } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { UserForm } from "./UserForm";

export const UserEdit = ({ id, ...props }: ObjectEditParams<CourseUser>) => {
  const updateMutation = useManagementUsersPartialUpdate();
  const destroyMutation = useManagementUsersDestroy();

  const { data } = useManagementUsersRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[
        ["api", "core", "course", "programs"],
        ["api", "core", "management", "users"],
        ["api", "core", "management", "classes"],
        ["api", "core", "management", "seating"],
        ["api", "core", "queues"],
      ]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={UserForm}
      extra={{ id }}
      {...props}
    />
  );
};

export const UserCreate = ({
  hanich = true,
  ...props
}: { hanich?: boolean } & ObjectCreateParams<CourseUser>) => {
  const createMutation = useManagementUsersCreate();

  return (
    <ObjectCreate
      formCacheName={hanich ? "hanich" : "segel"}
      queryPaths={[
        ["api", "core", "course", "programs"],
        ["api", "core", "management", "users"],
        ["api", "core", "management", "classes"],
        ["api", "core", "management", "seating"],
      ]}
      initialValues={{
        username: "",
        gender: GenderEnum.Female,
        clearance: hanich ? Clearance.Hanich : Clearance.Checker,
        status: StatusEnum.Present,
        classes: [],
        mentees: [],
        password: "",
        first_name: "",
        last_name: "",
        avatar: null,
        avatar_filename: "",
        checkers_brief: "",
        mentor: null,
        number: null,
        program: null,
        queue: null,
        user_queue: null,
        override_queue: null,
        confirmed: false,
        teacher: false,
        hostname: "",
        disable_queue: true,
        disable_user_queue: true,
      }}
      createMutation={createMutation}
      Form={UserForm}
      extra={undefined}
      {...props}
    />
  );
};
