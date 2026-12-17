import Breadcrumbs from "@mui/material/Breadcrumbs";
import Typography from "@mui/material/Typography";
import { FormikErrors, FormikTouched } from "formik";
import _ from "lodash";

import { useQueuesListSuspense } from "src/backend/api/core";
import { Queue } from "src/backend/api/core.schemas";
import { ObjectSelect } from "src/components/ObjectSelect";

export const QueueSelect = ({
  value,
  onSet,
  touched,
  errors,
  name,
  label,
  moduleOnly = false,
  showUserQueuesFirst = false,
  userDisplayName = undefined,
}: {
  value: number | null | undefined;
  onSet: (id: number | null) => void;
  touched?: boolean | FormikTouched<Queue | undefined>;
  errors?: string | string[] | FormikErrors<Queue | undefined>;
  name: string;
  label: string;
  moduleOnly?: boolean;
  showUserQueuesFirst?: boolean;
  userDisplayName?: string;
}) => {
  const { data: queues } = useQueuesListSuspense(
    moduleOnly ? { module__isnull: false } : {},
  );
  const queueObjects = showUserQueuesFirst
    ? _.flatten(_.partition(queues, (queue) => queue.user_name === userDisplayName))
    : queues;

  return (
    <ObjectSelect
      objects={queueObjects}
      objectToString={(option) => {
        const p = option.program_name ? `${option.program_name} / ` : "";
        const s =
          option.subject_name && option.subject_symbol
            ? `${option.subject_symbol}. ${option.subject_name} / `
            : "";
        const m =
          option.module_name && option.module_order
            ? `${option.module_order} - ${option.module_name} / `
            : "";
        const u = option.user_name ? `${option.user_name} / ` : "";
        return `${p}${s}${m}${u}${option.name}`;
      }}
      value={queues.find((queue) => queue.id == value) ?? null}
      setValue={(value) => {
        onSet(value ? value.id : null);
      }}
      name={name}
      label={label}
      errors={errors}
      touched={touched}
      customRender={(item) => (
        <Breadcrumbs dir="auto">
          {item.program_name && !item.user_name && (
            <Typography>{item.program_name}</Typography>
          )}
          {item.subject_name && (
            <Typography>
              {item.subject_symbol}. {item.subject_name}
            </Typography>
          )}
          {item.module_name && (
            <Typography>
              {item.module_order} - {item.module_name}
            </Typography>
          )}
          {item.user_name && <Typography>{item.user_name}</Typography>}
          <Typography sx={{ fontWeight: "bold" }}>{item.name}</Typography>
        </Breadcrumbs>
      )}
    />
  );
};
