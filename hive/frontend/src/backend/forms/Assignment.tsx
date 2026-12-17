import {
  useAssignmentsDestroy,
  useAssignmentsPartialUpdate,
  useAssignmentsRetrieveSuspense,
} from "src/backend/api/core";
import { Assignment } from "src/backend/api/core.schemas";
import { ObjectEditParams, ObjectEdit } from "src/backend/components/ObjectEdit";

import { AssignmentForm } from "./AssignmentForm";

export const AssignmentEdit = ({ id, ...props }: ObjectEditParams<Assignment>) => {
  const updateMutation = useAssignmentsPartialUpdate();
  const destroyMutation = useAssignmentsDestroy();

  const { data } = useAssignmentsRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPath={["api", "core", "assignments"]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={AssignmentForm}
      extra={undefined}
      {...props}
    />
  );
};
