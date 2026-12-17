import Breadcrumbs from "@mui/material/Breadcrumbs";
import Typography from "@mui/material/Typography";

import { useCourseModulesListSuspense } from "src/backend/api/core";
import { Module } from "src/backend/api/core.schemas";
import { ObjectSelect } from "src/components/ObjectSelect";

export const ModuleSelect = ({
  value,
  setValue,
}: {
  value: Module | null;
  setValue: (object: Module | null) => void;
}) => {
  const { data: modules } = useCourseModulesListSuspense();
  return (
    <ObjectSelect
      objects={modules}
      objectToString={(module) =>
        `${module.parent_program_name} / ${module.parent_subject_symbol}. ${module.parent_subject_name} / ${module.order} - ${module.name}`
      }
      customRender={(module) => (
        <Breadcrumbs dir="auto">
          <Typography dir="auto">{module.parent_program_name}</Typography>
          <Typography dir="auto">
            {module.parent_subject_symbol}. {module.parent_subject_name}
          </Typography>
          <Typography dir="auto" sx={{ fontWeight: "bold" }}>
            {module.order} - {module.name}
          </Typography>
        </Breadcrumbs>
      )}
      label="Module"
      name="module"
      value={value}
      setValue={(value) => {
        setValue(value);
      }}
      required
    />
  );
};
