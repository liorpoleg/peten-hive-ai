import { Queue } from "src/backend//api/core.schemas";
import { useQueuesDuplicateCreate } from "src/backend/api/core";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { DuplicateQueueForm } from "./DuplicateQueueForm";

export const DuplicateQueueCreate = (props: ObjectEditParams<Queue>) => {
  const createMutation = useQueuesDuplicateCreate();

  return (
    <ObjectEdit
      data={{ name: "" } as Queue}
      queryPath={["api", "core", "queues"]}
      updateMutation={createMutation}
      Form={DuplicateQueueForm}
      extra={undefined}
      {...props}
    />
  );
};
