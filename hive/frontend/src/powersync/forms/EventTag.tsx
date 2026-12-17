import { eq } from "drizzle-orm";

import { DrizzleCreate } from "src/powersync/components/DrizzleCreate";
import { DrizzleEdit } from "src/powersync/components/DrizzleEdit";
import {
  type DrizzleCreateParams,
  type DrizzleEditParams,
} from "src/powersync/components/types";
import { useDrizzle } from "src/powersync/hooks";
import { schedule_eventtag } from "src/powersync/schema";

import { EventTagForm, type EventTagFormValues } from "./EventTagForm";

interface EventTagData {
  id: string;
  name: string;
  color: string;
}

export const EventTagEdit = ({
  id,
  data,
  onUpdate,
  onCancel,
  onDestroy,
}: { id: string; data: EventTagData } & DrizzleEditParams) => {
  const db = useDrizzle();

  return (
    <DrizzleEdit
      data={{ name: data.name, color: data.color }}
      onSave={async (values: EventTagFormValues) => {
        await db
          .update(schedule_eventtag)
          .set({ name: values.name, color: values.color })
          .where(eq(schedule_eventtag.id, id));
      }}
      onDestroy={async () => {
        await db.delete(schedule_eventtag).where(eq(schedule_eventtag.id, id));
        onDestroy?.();
      }}
      onUpdate={onUpdate}
      onCancel={onCancel}
      Form={EventTagForm}
    />
  );
};

export const EventTagCreate = ({ ...props }: DrizzleCreateParams) => {
  const db = useDrizzle();

  return (
    <DrizzleCreate
      initialValues={{ name: "", color: "#607d8b" }}
      onSave={async (values: EventTagFormValues) => {
        const id = crypto.randomUUID();
        await db
          .insert(schedule_eventtag)
          .values({ id, name: values.name, color: values.color });
        return id;
      }}
      formCacheName="event-tag"
      Form={EventTagForm}
      {...props}
    />
  );
};
