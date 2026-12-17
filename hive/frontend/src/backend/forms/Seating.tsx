import {
  useManagementSeatingCreate,
  useManagementSeatingDestroy,
  useManagementSeatingRetrieveSuspense,
  useManagementSeatingUpdate,
} from "src/backend/api/core";
import { Seating } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { SeatingForm } from "./SeatingForm";

export const SeatingEdit = ({ id, ...props }: ObjectEditParams<Seating>) => {
  const updateMutation = useManagementSeatingUpdate();
  const destroyMutation = useManagementSeatingDestroy();

  const { data } = useManagementSeatingRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[
        ["api", "core", "management", "classes"],
        ["api", "core", "management", "users"],
        ["api", "core", "management", "seating"],
      ]}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      id={id}
      Form={SeatingForm}
      extra={{ classroom: data.classroom }}
      {...props}
    />
  );
};

export const SeatingCreate = ({
  classroom,
  ...props
}: { classroom: number } & ObjectCreateParams<Seating>) => {
  const createMutation = useManagementSeatingCreate();

  return (
    <ObjectCreate
      formCacheName="seating"
      queryPaths={[
        ["api", "core", "management", "classes"],
        ["api", "core", "management", "users"],
        ["api", "core", "management", "seating"],
      ]}
      initialValues={{
        hostname: "",
        x: 0,
        y: 0,
        hanich: null,
        classroom,
      }}
      createMutation={createMutation}
      Form={SeatingForm}
      extra={{ classroom }}
      {...props}
    />
  );
};
