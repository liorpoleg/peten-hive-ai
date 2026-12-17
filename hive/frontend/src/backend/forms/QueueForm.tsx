import Grid from "@mui/material/Grid";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import * as Yup from "yup";

import { useCourseModulesListSuspense } from "src/backend/api/core";
import { QueueRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { ModuleSelect } from "src/filters/ModuleSelect";

export const QueueForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  isDestroying,
  extra,
  formCacheName,
}: {
  initialValues: QueueRequest;
  onSubmit: (object: QueueRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  extra: { module?: number; user?: number; isCreating: boolean };
  formCacheName: string;
}) => {
  const { data: modules } = useCourseModulesListSuspense();

  const validationSchema = Yup.object({
    name: Yup.string().required("Please set queue name"),
    description: Yup.string().optional(),
  });

  const forModule = extra.isCreating ? extra.module : (initialValues.module ?? null);

  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        description: initialValues.description ?? "",
        module: forModule ? modules.find((m) => m.id == forModule) : null,
      }}
      validationSchema={validationSchema}
      onSubmit={(queue, actions) => {
        onSubmit({
          ...queue,
          module: extra.isCreating
            ? (extra.module ?? null)
            : queue.module
              ? queue.module.id
              : null,
          user: extra.user ?? null,
        });
        actions.setSubmitting(false);
      }}
    >
      {({ submitForm, isSubmitting, isValid, values, setFieldValue }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          onDestroy={onDestroy}
          isDestroying={isDestroying}
          saveButtonLabel={saveButtonLabel}
          name={initialValues.name}
          isLoading={isLoading}
        >
          <Grid size={12}>
            <Field
              required
              component={TextField}
              name="name"
              label="Name"
              sx={{ width: "100%" }}
            />
          </Grid>
          <Grid size={12}>
            <Field
              component={TextField}
              name="description"
              label="Description"
              sx={{ width: "100%" }}
            />
          </Grid>
          {forModule && !extra.isCreating && (
            <Grid size={12}>
              <ModuleSelect
                value={values.module ?? null}
                setValue={(value) => setFieldValue("module", value)}
              />
            </Grid>
          )}
        </ObjectForm>
      )}
    </Formik>
  );
};
