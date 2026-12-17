import Breadcrumbs from "@mui/material/Breadcrumbs";
import Typography from "@mui/material/Typography";

import { useCourseSubjectsListSuspense } from "src/backend/api/core";
import { Subject } from "src/backend/api/core.schemas";
import { ObjectSelect } from "src/components/ObjectSelect";

export const SubjectSelect = ({
  value,
  setValue,
}: {
  value: Subject | null;
  setValue: (object: Subject | null) => void;
}) => {
  const { data: subjects } = useCourseSubjectsListSuspense();
  return (
    <ObjectSelect
      objects={subjects}
      objectToString={(subject) =>
        `${subject.parent_program_name} / ${subject.symbol}. ${subject.name}`
      }
      customRender={(subject) => (
        <Breadcrumbs dir="auto">
          <Typography dir="auto">{subject.parent_program_name}</Typography>
          <Typography dir="auto" sx={{ fontWeight: "bold" }}>
            {subject.symbol}. {subject.name}
          </Typography>
        </Breadcrumbs>
      )}
      label="Subject"
      name="subject"
      value={value}
      setValue={(value) => {
        setValue(value);
      }}
      required
    />
  );
};
