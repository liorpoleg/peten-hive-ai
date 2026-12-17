import {
  useScheduleLessonsCreate,
  useScheduleLessonsDestroy,
  useScheduleLessonsPartialUpdate,
  useScheduleLessonsRetrieveSuspense,
} from "src/backend/api/core";
import { Lesson } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { LessonForm } from "./LessonForm";

export const LessonEdit = ({ id, ...props }: ObjectEditParams<Lesson>) => {
  const updateMutation = useScheduleLessonsPartialUpdate();
  const destroyMutation = useScheduleLessonsDestroy();

  const { data } = useScheduleLessonsRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[["api", "core", "schedule", "lessons"]]}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      id={id}
      Form={LessonForm}
      extra={{ isCreating: false, moduleId: data.module_id }}
      {...props}
    />
  );
};

export const LessonCreate = ({
  moduleId,
  ...props
}: { moduleId: number } & ObjectCreateParams<Lesson>) => {
  const createMutation = useScheduleLessonsCreate();

  return (
    <ObjectCreate
      formCacheName="lesson"
      queryPaths={[["api", "core", "schedule", "lessons"]]}
      initialValues={{
        name: "",
        module_id: moduleId,
        description: "",
      }}
      createMutation={createMutation}
      Form={LessonForm}
      extra={{ isCreating: true, moduleId }}
      {...props}
    />
  );
};
