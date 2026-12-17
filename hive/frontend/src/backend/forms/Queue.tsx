import {
  useQueuesCreate,
  useQueuesDestroy,
  useQueuesPartialUpdate,
  useQueuesRetrieveSuspense,
} from "src/backend/api/core";
import { Queue } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { QueueForm } from "./QueueForm";

export const QueueEdit = ({ id, ...props }: ObjectEditParams<Queue>) => {
  const updateMutation = useQueuesPartialUpdate();
  const destroyMutation = useQueuesDestroy();

  const { data } = useQueuesRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[
        ["api", "core", "queues"],
        ["api", "core", "schedule", "lessons"],
      ]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={QueueForm}
      extra={{
        user: data.user ?? undefined,
        module: data.module ?? undefined,
        isCreating: false,
      }}
      {...props}
    />
  );
};

export const QueueCreate = ({
  user,
  module,
  ...props
}: {
  module?: number;
  user?: number;
} & ObjectCreateParams<Queue>) => {
  const createMutation = useQueuesCreate();

  return (
    <ObjectCreate
      formCacheName="queue"
      queryPath={["api", "core", "queues"]}
      initialValues={{
        name: "",
        description: "",
        user: user ?? null,
        module: module ?? null,
      }}
      createMutation={createMutation}
      Form={QueueForm}
      extra={{ user, module, isCreating: true }}
      {...props}
    />
  );
};
