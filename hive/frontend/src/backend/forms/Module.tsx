import {
  useCourseModulesCreate,
  useCourseModulesDestroy,
  useCourseModulesPartialUpdate,
  useCourseModulesRetrieveSuspense,
} from "src/backend/api/core";
import { Module } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { ModuleForm } from "./ModuleForm";

export const ModuleEdit = ({
  parentSubject,
  id,
  ...props
}: {
  parentSubject: number;
} & ObjectEditParams<Module>) => {
  const updateMutation = useCourseModulesPartialUpdate();
  const destroyMutation = useCourseModulesDestroy();

  const { data } = useCourseModulesRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[
        ["api", "core", "course", "modules"],
        ["api", "core", "schedule", "lessons"],
      ]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={ModuleForm}
      extra={{ parentSubject, isCreating: false }}
      {...props}
    />
  );
};

export const ModuleCreate = ({
  parentSubject,
  ...props
}: {
  parentSubject: number;
} & ObjectCreateParams<Module>) => {
  const createMutation = useCourseModulesCreate();

  return (
    <ObjectCreate
      formCacheName="module"
      queryPath={["api", "core", "course", "modules"]}
      initialValues={{
        parent_subject: parentSubject,
        name: "",
        order: "",
        segel_brief: "",
      }}
      createMutation={createMutation}
      Form={ModuleForm}
      extra={{ parentSubject, isCreating: true }}
      {...props}
    />
  );
};
