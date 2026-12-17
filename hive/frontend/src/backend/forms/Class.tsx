import {
  useManagementClassesCreate,
  useManagementClassesDestroy,
  useManagementClassesPartialUpdate,
  useManagementClassesRetrieveSuspense,
} from "src/backend/api/core";
import { Class, ClassTypeEnum } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { ClassForm } from "./ClassForm";

export const ClassEdit = ({ id, ...props }: ObjectEditParams<Class>) => {
  const updateMutation = useManagementClassesPartialUpdate();
  const destroyMutation = useManagementClassesDestroy();

  const { data } = useManagementClassesRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[
        ["api", "core", "management", "classes"],
        ["api", "core", "management", "users"],
        ["api", "core", "management", "seating"],
      ]}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      id={id}
      Form={ClassForm}
      extra={{ isCreating: false, id }}
      {...props}
    />
  );
};

export const ClassCreate = ({ ...props }: ObjectCreateParams<Class>) => {
  const createMutation = useManagementClassesCreate();

  return (
    <ObjectCreate
      formCacheName="class"
      queryPaths={[
        ["api", "core", "management", "classes"],
        ["api", "core", "management", "users"],
        ["api", "core", "management", "seating"],
      ]}
      initialValues={{
        name: "",
        email: "",
        description: "",
        users: [],
        program: null as unknown as number,
        type: ClassTypeEnum.Student_Group,
        classes: [],
      }}
      createMutation={createMutation}
      Form={ClassForm}
      extra={{ isCreating: true, id: null }}
      {...props}
    />
  );
};
