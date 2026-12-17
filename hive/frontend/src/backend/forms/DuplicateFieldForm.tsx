import Grid from "@mui/material/Grid";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import * as Yup from "yup";

import { DuplicateFormFieldRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";

export const DuplicateFieldForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  formCacheName,
}: {
  initialValues: DuplicateFormFieldRequest;
  onSubmit: (object: DuplicateFormFieldRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  formCacheName: string;
}) => {
  const validationSchema = Yup.object({
    name: Yup.string().required("Please set field name"),
  });

  return (
    <Formik
      enableReinitialize
      initialValues={initialValues}
      validationSchema={validationSchema}
      onSubmit={(field, actions) => {
        onSubmit(field);
        actions.setSubmitting(false);
      }}
    >
      {({ submitForm, isSubmitting, isValid }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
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
        </ObjectForm>
      )}
    </Formik>
  );
};
