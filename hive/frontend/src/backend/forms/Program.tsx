import {
  useCourseProgramsCreate,
  useCourseProgramsDestroy,
  useCourseProgramsPartialUpdate,
  useCourseProgramsRetrieveSuspense,
} from "src/backend/api/core";
import { Program } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { ProgramForm } from "./ProgramForm";

export const ProgramEdit = ({ id, ...props }: ObjectEditParams<Program>) => {
  const updateMutation = useCourseProgramsPartialUpdate();
  const destroyMutation = useCourseProgramsDestroy();

  const { data } = useCourseProgramsRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[
        ["api", "core", "course", "programs"],
        ["api", "core", "management", "users"],
      ]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={ProgramForm}
      extra={{ id }}
      {...props}
    />
  );
};

export const ProgramCreate = ({ ...props }: ObjectCreateParams<Program>) => {
  const createMutation = useCourseProgramsCreate();

  return (
    <ObjectCreate
      formCacheName="program"
      queryPaths={[
        ["api", "core", "course", "programs"],
        ["api", "core", "management", "users"],
      ]}
      initialValues={{
        name: "",
        checker: null as unknown as number,
        default_class: null,
        auto_toilet: false,
        auto_toilet_count: 0,
        auto_room: false,
        auto_schedule: false,
        hanich_day_only: true,
        hanich_classes_only: false,
        hanich_raise_hand: false,
        hanich_schedule: true,
      }}
      createMutation={createMutation}
      Form={ProgramForm}
      extra={{ id: undefined }}
      {...props}
    />
  );
};
