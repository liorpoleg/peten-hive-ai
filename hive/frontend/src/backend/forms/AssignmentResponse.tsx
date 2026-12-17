import {
  useAssignmentsResponsesCreate,
  useAssignmentsResponsesDestroy,
  useAssignmentsResponsesPartialUpdate,
  useAssignmentsResponsesRetrieveSuspense,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import {
  AssignmentResponse,
  AssignmentResponseTypeEnum,
  GenderEnum,
} from "src/backend/api/core.schemas";
import {
  NestedObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import {
  NestedObjectEdit,
  ObjectEditParams,
} from "src/backend/components/ObjectEdit";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { AssignmentResponseForm } from "./AssignmentResponseForm";

export const AssignmentResponseEdit = ({
  id,
  parentId,
  exerciseId,
  gender,
  ...props
}: {
  gender?: GenderEnum;
  exerciseId: number;
  parentId: number;
} & ObjectEditParams<AssignmentResponse>) => {
  const updateMutation = useAssignmentsResponsesPartialUpdate();
  const destroyMutation = useAssignmentsResponsesDestroy();

  const { data } = useAssignmentsResponsesRetrieveSuspense(parentId, id);
  const { data: user } = useManagementUsersRetrieveSuspense(data.user);

  return (
    <NestedObjectEdit
      queryPaths={[
        ["api", "core", "assignments"],
        ["api", "core", "course", "exercises"],
      ]}
      id={id}
      parent={{ id: parentId }}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={AssignmentResponseForm}
      updateButtonLabel="Update"
      extra={{
        exercise: exerciseId,
        isCreating: false,
        userClearance: user.clearance,
        gender,
      }}
      {...props}
    />
  );
};

export const AssignmentResponseCreate = ({
  parentId,
  exerciseId,
  gender,
  ...props
}: {
  exerciseId: number;
  parentId: number;
  gender?: GenderEnum;
} & ObjectCreateParams<AssignmentResponse>) => {
  const createMutation = useAssignmentsResponsesCreate();

  const { isChecker } = useImmutableUserData();

  return (
    <NestedObjectCreate
      formCacheName={`${parentId}_assignment_response`}
      queryPaths={[
        ["api", "core", "assignments"],
        ["api", "core", "course", "exercises"],
      ]}
      initialValues={{
        contents: [],
        hide_checker_name: true,
        segel_only: false,
        response_type: isChecker
          ? AssignmentResponseTypeEnum.Done
          : AssignmentResponseTypeEnum.Submission,
        file: null,
        file_name: "",
        dear_student:
          import.meta.env.HIVE_DEAR_STUDENT_DEFAULT == "True" ? true : false,
      }}
      parent={{ id: parentId }}
      createMutation={createMutation}
      Form={AssignmentResponseForm}
      createButtonLabel="Respond"
      extra={{
        exercise: exerciseId,
        isCreating: true,
        gender,
      }}
      {...props}
    />
  );
};
