import { DuplicateFormFieldRequest } from "src/backend//api/core.schemas";
import { useCourseExercisesFieldsDuplicateCreate } from "src/backend/api/core";
import {
  ObjectEditParams,
  NestedObjectEdit,
} from "src/backend/components/ObjectEdit";

import { DuplicateFieldForm } from "./DuplicateFieldForm";

export const DuplicateFieldCreate = ({
  parentId,
  ...props
}: { parentId: number } & ObjectEditParams<DuplicateFormFieldRequest>) => {
  const createMutation = useCourseExercisesFieldsDuplicateCreate();

  return (
    <NestedObjectEdit
      data={{ name: "" } as DuplicateFormFieldRequest}
      parent={{ id: parentId }}
      queryPaths={[
        ["api", "core", "assignments"],
        ["api", "core", "course", "exercises", `${parentId}`, "fields"],
      ]}
      updateMutation={createMutation}
      Form={DuplicateFieldForm}
      extra={undefined}
      {...props}
    />
  );
};
