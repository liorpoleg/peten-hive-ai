import { useManagementClassesLessonCreate } from "src/backend/api/core";
import { Class } from "src/backend/api/core.schemas";
import {
  SetObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";

import { SetLessonForm } from "./SetLessonForm";

export const SetLesson = ({
  currentClass,
  ...props
}: {
  currentClass: Class;
} & ObjectCreateParams<void>) => {
  const createMutation = useManagementClassesLessonCreate();

  return (
    <SetObjectCreate
      formCacheName="set_lesson"
      queryPaths={[["api", "core", "management", "users"]]}
      id={currentClass.id}
      initialValues={{ lesson: null }}
      createMutation={createMutation}
      Form={SetLessonForm}
      extra={{ name: currentClass.name }}
      createButtonLabel="Assign"
      {...props}
    />
  );
};
