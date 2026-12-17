import {
  useQueuesItemsCreate,
  useQueuesItemsDestroy,
  useQueuesItemsPartialUpdate,
  useQueuesItemsRetrieveSuspense,
} from "src/backend/api/core";
import { QueueItem } from "src/backend/api/core.schemas";
import {
  NestedObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import {
  NestedObjectEdit,
  ObjectEditParams,
} from "src/backend/components/ObjectEdit";

import { QueueItemForm, QueueItemUpdateForm } from "./QueueItemForm";

export const QueueItemEdit = ({
  id,
  parentId,
  ...props
}: {
  parentId: number;
} & ObjectEditParams<QueueItem>) => {
  const updateMutation = useQueuesItemsPartialUpdate();
  const destroyMutation = useQueuesItemsDestroy();

  const { data } = useQueuesItemsRetrieveSuspense(parentId, id);

  return (
    <NestedObjectEdit
      queryPath={["api", "core", "queues", `${parentId}`]}
      id={id}
      parent={{ id: parentId }}
      data={
        {
          ...data,
          set_exercise_id: null,
          set_module_id: null,
          set_nested_queue_id: null,
        } as QueueItem
      }
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={QueueItemUpdateForm}
      extra={{
        parent: parentId,
        id,
        order: data.order,
      }}
      {...props}
    />
  );
};

export const QueueItemCreate = ({
  parentId,
  order,
  ...props
}: {
  order: number;
  parentId: number;
} & ObjectCreateParams<QueueItem>) => {
  const createMutation = useQueuesItemsCreate();

  return (
    <NestedObjectCreate
      formCacheName={`${parentId}_queue_item`}
      queryPath={["api", "core", "queues", `${parentId}`]}
      initialValues={{
        order,
        set_exercise_id: null,
        set_nested_queue_id: null,
        set_module_id: null,
        queue_rule: "Wait For Submitted",
        continue_on_redo: false,
        enabled: true,
        set_tags_id: [],
      }}
      parent={{ id: parentId }}
      createMutation={createMutation}
      Form={QueueItemForm}
      extra={{
        parent: parentId,
        id: 0,
        order,
      }}
      {...props}
    />
  );
};
