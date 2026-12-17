import { Assignment } from "src/backend//api/core.schemas";
import {
  useAssignmentsPartialUpdate,
  useAssignmentsRetrieveSuspense,
} from "src/backend/api/core";
import { ObjectEditParams, ObjectEdit } from "src/backend/components/ObjectEdit";

import { AssignmentTimerForm } from "./AssignmentTimerForm";

export const AssignmentTimerEdit = ({
  id,
  ...props
}: ObjectEditParams<Assignment>) => {
  const updateMutation = useAssignmentsPartialUpdate();

  const { data } = useAssignmentsRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPath={["api", "core", "assignments"]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      Form={AssignmentTimerForm}
      extra={undefined}
      {...props}
    />
  );
};
