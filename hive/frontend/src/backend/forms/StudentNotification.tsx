import { useCourseExercisesNotifyStudentsCreate } from "src/backend/api/core";
import {
  AssignmentResponseTypeEnum,
  GenderEnum,
} from "src/backend/api/core.schemas";
import {
  ObjectCreateParams,
  SetObjectCreate,
} from "src/backend/components/ObjectCreate";

import { AssignmentResponseForm } from "./AssignmentResponseForm";

export const StudentNotificationCreate = ({
  exercise,
  currentlyAssigned,
  classes,
  ...props
}: {
  exercise: number;
  currentlyAssigned: boolean;
  classes: number[];
} & ObjectCreateParams<void>) => {
  const createMutation = useCourseExercisesNotifyStudentsCreate();

  return (
    <SetObjectCreate
      id={exercise}
      formCacheName={`${exercise}_notify_students`}
      queryPaths={[
        ["api", "core", "assignments"],
        ["api", "core", "course", "exercises"],
      ]}
      initialValues={{
        contents: [],
        hide_checker_name: true,
        segel_only: false,
        response_type: AssignmentResponseTypeEnum.Comment,
        file: null,
        file_name: "",
        dear_student: true,
      }}
      // @ts-expect-error createMutation also gets classes and assigned_type
      createMutation={createMutation}
      Form={AssignmentResponseForm}
      createButtonLabel="Notify"
      extra={{
        exercise,
        isCreating: true,
        gender: GenderEnum.NonBinary,
        notify: { currentlyAssigned, classes },
      }}
      {...props}
    />
  );
};
