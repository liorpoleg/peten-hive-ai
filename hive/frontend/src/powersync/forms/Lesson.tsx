import { DrizzleCreate } from "src/powersync/components/DrizzleCreate";
import { type DrizzleCreateParams } from "src/powersync/components/types";
import { useDrizzle } from "src/powersync/hooks";
import { schedule_lesson } from "src/powersync/schema";

import { LessonForm, type LessonFormValues } from "./LessonForm";

export const LessonCreate = ({ ...props }: DrizzleCreateParams) => {
  const db = useDrizzle();

  return (
    <DrizzleCreate
      initialValues={{ name: "", module: null }}
      onSave={async (values: LessonFormValues) => {
        if (!values.module) throw new Error("Module is required");
        const id = crypto.randomUUID();
        await db.insert(schedule_lesson).values({
          id,
          name: values.name,
          module_id: values.module.id,
          subject_id: values.module.subject_id,
        });
        return id;
      }}
      formCacheName="lesson"
      Form={LessonForm}
      {...props}
    />
  );
};
