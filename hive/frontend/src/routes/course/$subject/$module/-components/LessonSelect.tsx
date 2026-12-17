import Breadcrumbs from "@mui/material/Breadcrumbs";
import Typography from "@mui/material/Typography";
import { FormikErrors, FormikTouched } from "formik";

import { useScheduleLessonsListSuspense } from "src/backend/api/core";
import { Lesson } from "src/backend/api/core.schemas";
import { ObjectSelect } from "src/components/ObjectSelect";

export const LessonSelect = ({
  value,
  onSet,
  touched,
  errors,
  name,
  label,
}: {
  value: number | null | undefined;
  onSet: (id: number | null) => void;
  touched?: boolean | FormikTouched<Lesson | undefined>;
  errors?: string | string[] | FormikErrors<Lesson | undefined>;
  name: string;
  label: string;
}) => {
  const { data: lessons } = useScheduleLessonsListSuspense();

  return (
    <ObjectSelect
      objects={lessons}
      objectToString={(option) =>
        `${option.program_name} / ${option.subject_symbol}. ${option.subject_name} / ${option.module_order} - ${option.module_name}${option.name == option.module_name ? "" : ` / ${option.name}`}`
      }
      value={lessons.find((lesson) => lesson.id == value) ?? null}
      setValue={(value) => {
        onSet(value ? value.id : null);
      }}
      name={name}
      label={label}
      errors={errors}
      touched={touched}
      customRender={(item) => (
        <Breadcrumbs>
          <Typography>{item.program_name}</Typography>

          <Typography>
            {item.subject_symbol}. {item.subject_name}
          </Typography>

          <Typography sx={{ fontWeight: "bold" }}>
            {item.module_order} - {item.module_name}
          </Typography>

          {item.name != item.module_name && (
            <Typography sx={{ fontWeight: "bold" }}>{item.name}</Typography>
          )}
        </Breadcrumbs>
      )}
    />
  );
};
