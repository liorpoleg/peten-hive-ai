import {
  useCourseExercisesCreate,
  useCourseExercisesDestroy,
  useCourseExercisesPartialUpdate,
  useCourseExercisesRetrieveSuspense,
} from "src/backend/api/core";
import { Exercise, ExercisePreviewTypes } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { ExerciseForm } from "./ExerciseForm";

export const ExerciseEdit = ({
  parentModule,
  id,
  ...props
}: {
  parentModule: number;
} & ObjectEditParams<Exercise>) => {
  const updateMutation = useCourseExercisesPartialUpdate();
  const destroyMutation = useCourseExercisesDestroy();

  const { data } = useCourseExercisesRetrieveSuspense(id);

  return (
    <ObjectEdit
      id={id}
      queryPath={["api", "core", "course", "exercises"]}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={ExerciseForm}
      extra={{ parentModule, isCreating: false }}
      {...props}
    />
  );
};

export const ExerciseCreate = ({
  parentModule,
  ...props
}: {
  parentModule: number;
} & ObjectCreateParams<Exercise>) => {
  const createMutation = useCourseExercisesCreate();
  return (
    <ObjectCreate
      formCacheName="exercise"
      queryPath={["api", "core", "course", "exercises"]}
      initialValues={{
        parent_module: parentModule,
        name: "",
        order: "",
        patbas: "Never",
        preview: ExercisePreviewTypes.Disabled,
        patbas_preview: ExercisePreviewTypes.Disabled,
        patbas_download: false,
        download: true,
        autodone: false,
        tags: [],
        on_creation_data: {},
        expected_duration: null,
        autocheck_tag: "",
        is_lecture: false,
        style: "",
        segel_brief: "",
      }}
      createMutation={createMutation}
      Form={ExerciseForm}
      extra={{ parentModule, isCreating: true }}
      {...props}
    />
  );
};
