import { eq } from "drizzle-orm";

import { fromSqliteBool, toSqliteBool } from "src/powersync/components/booleans";
import { DrizzleCreate } from "src/powersync/components/DrizzleCreate";
import { DrizzleEdit } from "src/powersync/components/DrizzleEdit";
import {
  type DrizzleCreateParams,
  type DrizzleEditParams,
} from "src/powersync/components/types";
import { useDrizzle } from "src/powersync/hooks";
import { schedule_eventcategory } from "src/powersync/schema";

import { CategoryForm, type CategoryFormValues } from "./CategoryForm";

export interface CategoryData {
  id: string;
  name: string;
  color: string;
  has_lesson: number | null;
  visible_to_students: number | null;
  students_see_subject: number | null;
  hide_details_in_review: number | null;
}

export const CategoryEdit = ({
  id,
  data,
  onUpdate,
  onCancel,
  onDestroy,
}: { id: string; data: CategoryData } & DrizzleEditParams) => {
  const db = useDrizzle();

  return (
    <DrizzleEdit
      data={{
        name: data.name,
        color: data.color,
        has_lesson: fromSqliteBool(data.has_lesson),
        visible_to_students: fromSqliteBool(data.visible_to_students),
        students_see_subject: fromSqliteBool(data.students_see_subject),
        hide_details_in_review: fromSqliteBool(data.hide_details_in_review),
      }}
      onSave={async (values: CategoryFormValues) => {
        await db
          .update(schedule_eventcategory)
          .set({
            name: values.name,
            color: values.color,
            has_lesson: toSqliteBool(values.has_lesson),
            visible_to_students: toSqliteBool(values.visible_to_students),
            students_see_subject: toSqliteBool(values.students_see_subject),
            hide_details_in_review: toSqliteBool(values.hide_details_in_review),
          })
          .where(eq(schedule_eventcategory.id, id));
      }}
      onDestroy={async () => {
        await db
          .delete(schedule_eventcategory)
          .where(eq(schedule_eventcategory.id, id));
        onDestroy?.();
      }}
      onUpdate={onUpdate}
      onCancel={onCancel}
      Form={CategoryForm}
    />
  );
};

export const CategoryCreate = ({ ...props }: DrizzleCreateParams) => {
  const db = useDrizzle();

  return (
    <DrizzleCreate
      initialValues={{
        name: "",
        color: "#000000",
        has_lesson: false,
        visible_to_students: true,
        students_see_subject: false,
        hide_details_in_review: true,
      }}
      onSave={async (values: CategoryFormValues) => {
        const id = crypto.randomUUID();
        await db.insert(schedule_eventcategory).values({
          id,
          name: values.name,
          color: values.color,
          has_lesson: toSqliteBool(values.has_lesson),
          visible_to_students: toSqliteBool(values.visible_to_students),
          students_see_subject: toSqliteBool(values.students_see_subject),
          hide_details_in_review: toSqliteBool(values.hide_details_in_review),
        });
        return id;
      }}
      formCacheName="category"
      Form={CategoryForm}
      {...props}
    />
  );
};
