import Grid from "@mui/material/Grid";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import * as Yup from "yup";

import { useCourseModulesListSuspense } from "src/backend/api/core";
import { LessonRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { ModuleSelect } from "src/filters/ModuleSelect";

export const LessonForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  formCacheName,
  isDestroying,
  extra,
}: {
  initialValues: LessonRequest;
  onSubmit: (object: LessonRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
  extra: { isCreating: boolean; moduleId: number };
}) => {
  const { data: modules } = useCourseModulesListSuspense();

  const validationSchema = Yup.object({
    name: Yup.string().required("Please set lesson name"),
  });

  const forModule = extra.isCreating ? extra.moduleId : initialValues.module_id;
  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        module: modules.find((m) => m.id == forModule),
        description: initialValues.description ?? "",
      }}
      validationSchema={validationSchema}
      onSubmit={(lesson, actions) => {
        onSubmit({
          ...lesson,
          module_id: extra.isCreating
            ? extra.moduleId
            : // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
              lesson.module!.id,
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
          {forModule && !extra.isCreating && (
            <Grid size={12}>
              <ModuleSelect
                value={values.module ?? null}
                setValue={(value) => setFieldValue("module", value)}
              />
            </Grid>
          )}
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
        </ObjectForm>
      )}
    </Formik>
  );
};
