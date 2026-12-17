import {
  useCourseSubjectsCreate,
  useCourseSubjectsDestroy,
  useCourseSubjectsPartialUpdate,
  useCourseSubjectsRetrieveSuspense,
} from "src/backend/api/core";
import { Subject } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { SubjectForm } from "./SubjectForm";

export const SubjectEdit = ({ id, ...props }: ObjectEditParams<Subject>) => {
  const updateMutation = useCourseSubjectsPartialUpdate();
  const destroyMutation = useCourseSubjectsDestroy();

  const { data } = useCourseSubjectsRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[
        ["api", "core", "course", "subjects"],
        ["api", "core", "queues"],
      ]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={SubjectForm}
      extra={undefined}
      {...props}
    />
  );
};

export const SubjectCreate = ({ ...props }: ObjectCreateParams<Subject>) => {
  const createMutation = useCourseSubjectsCreate();

  return (
    <ObjectCreate
      formCacheName="subject"
      queryPaths={[
        ["api", "core", "course", "subjects"],
        ["api", "core", "queues"],
      ]}
      initialValues={{
        parent_program: null as unknown as number,
        name: "",
        symbol: "",
        color: "#b0b0b0",
        segel_brief: "",
      }}
      createMutation={createMutation}
      Form={SubjectForm}
      extra={undefined}
      {...props}
    />
  );
};
