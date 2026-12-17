import Grid from "@mui/material/Grid";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import * as Yup from "yup";

import { ObjectForm } from "src/backend/components/ObjectForm";
import { ColorPicker } from "src/components/ColorPicker";

export interface EventTagFormValues {
  name: string;
  color: string;
}

const validationSchema = Yup.object({
  name: Yup.string().required("Tag name is required"),
  color: Yup.string().required("Required"),
});

export const EventTagForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  isDestroying,
  formCacheName,
}: {
  initialValues: EventTagFormValues;
  onSubmit: (values: EventTagFormValues) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
}) => (
  <Formik
    enableReinitialize
    initialValues={initialValues}
    validationSchema={validationSchema}
    onSubmit={(response, actions) => {
      onSubmit(response);
      actions.setSubmitting(false);
    }}
  >
    {({ submitForm, isSubmitting, isValid, values }) => (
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
          <ColorPicker
            required
            name="color"
            label="Color"
            colorChoice={values.color}
          />
        </Grid>
      </ObjectForm>
    )}
  </Formik>
);
