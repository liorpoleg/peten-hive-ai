import Grid from "@mui/material/Grid";
import { Formik } from "formik";

import { SetLessonRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { LessonSelect } from "src/routes/course/$subject/$module/-components/LessonSelect";

export const SetLessonForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  extra,
  formCacheName,
}: {
  initialValues: SetLessonRequest;
  onSubmit: (object: SetLessonRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  extra: { name: string };
  formCacheName: string;
}) => (
  <Formik
    enableReinitialize
    initialValues={initialValues}
    onSubmit={(response, actions) => {
      onSubmit(response);
      actions.setSubmitting(false);
    }}
  >
    {({
      submitForm,
      isSubmitting,
      isValid,
      touched,
      errors,
      values,
      setFieldValue,
    }) => (
      <ObjectForm
        formCacheName={formCacheName}
        submitForm={submitForm}
        enabled={!isSubmitting && isValid}
        onCancel={onCancel}
        saveButtonLabel={saveButtonLabel}
        name={extra.name}
        isLoading={isLoading}
      >
        <Grid size={12}>
          <LessonSelect
            value={values.lesson}
            onSet={(id) => setFieldValue("lesson", id)}
            name="lesson"
            label="Lesson"
            errors={errors.lesson}
            touched={touched.lesson}
          />
        </Grid>
      </ObjectForm>
    )}
  </Formik>
);
