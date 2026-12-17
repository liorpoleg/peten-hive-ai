import {
  useCourseExercisesFieldsCreate,
  useCourseExercisesFieldsDestroy,
  useCourseExercisesFieldsPartialUpdate,
  useCourseExercisesFieldsRetrieveSuspense,
} from "src/backend/api/core";
import { FormField } from "src/backend/api/core.schemas";
import {
  NestedObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import {
  NestedObjectEdit,
  ObjectEditParams,
} from "src/backend/components/ObjectEdit";

import { FieldForm } from "./FieldForm";

export const FieldEdit = ({
  id,
  parentId,
  ...props
}: { parentId: number } & ObjectEditParams<FormField>) => {
  const updateMutation = useCourseExercisesFieldsPartialUpdate();
  const destroyMutation = useCourseExercisesFieldsDestroy();

  const { data } = useCourseExercisesFieldsRetrieveSuspense(parentId, id);

  return (
    <NestedObjectEdit
      queryPaths={[
        ["api", "core", "assignments"],
        ["api", "core", "course", "exercises", `${parentId}`, "fields"],
      ]}
      id={id}
      parent={{ id: parentId }}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={FieldForm}
      extra={undefined}
      {...props}
    />
  );
};

export const FieldCreate = ({
  parentId,
  ...props
}: { parentId: number } & ObjectCreateParams<FormField>) => {
  const createMutation = useCourseExercisesFieldsCreate();

  return (
    <NestedObjectCreate
      formCacheName="field"
      queryPaths={[
        ["api", "core", "assignments"],
        ["api", "core", "course", "exercises", `${parentId}`, "fields"],
      ]}
      initialValues={{
        name: "",
        segel_only: true,
        required: false,
        hanich_responses: false,
        staff_responses: true,
        type: "text",
        order: 9999,
        has_value: true,
        description: "",
        metadata: {},
        lower_limit: "" as unknown as number,
        upper_limit: "" as unknown as number,
        choices: [],
        groups: [],
      }}
      parent={{ id: parentId }}
      createMutation={createMutation}
      Form={FieldForm}
      extra={undefined}
      {...props}
    />
  );
};
