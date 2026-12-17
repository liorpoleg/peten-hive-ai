import { useManagementClassesQueueCreate } from "src/backend/api/core";
import { Class } from "src/backend/api/core.schemas";
import {
  SetObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";

import { SetQueueForm } from "./SetQueueForm";

export const SetQueue = ({
  currentClass,
  ...props
}: {
  currentClass: Class;
} & ObjectCreateParams<void>) => {
  const createMutation = useManagementClassesQueueCreate();

  return (
    <SetObjectCreate
      formCacheName="set_queue"
      queryPaths={[
        ["api", "core", "queues"],
        ["api", "core", "management", "users"],
      ]}
      id={currentClass.id}
      initialValues={{ queue: null }}
      createMutation={createMutation}
      Form={SetQueueForm}
      extra={{ name: currentClass.name }}
      createButtonLabel="Assign"
      {...props}
    />
  );
};
