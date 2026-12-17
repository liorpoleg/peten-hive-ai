import { useNotificationCreate } from "src/backend/api/core";
import { Notification } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";

import { NotificationForm } from "./NotificationForm";

export const NotificationCreate = ({
  assignment,
  help,
  extra,
  ...props
}: {
  assignment: number | undefined;
  help: number | undefined;
  extra: { user: number };
} & ObjectCreateParams<Notification>) => {
  const createMutation = useNotificationCreate();

  return (
    <ObjectCreate
      formCacheName=""
      queryPath={["api", "core", "notifications"]}
      initialValues={{
        assignment: assignment ?? null,
        help: help ?? null,
        user: null as unknown as number,
        comment: "",
        was_read: false,
      }}
      createMutation={createMutation}
      Form={NotificationForm}
      extra={extra}
      {...props}
    />
  );
};
