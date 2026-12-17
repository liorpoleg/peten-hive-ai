import Checkbox from "@mui/material/Checkbox";
import FormControlLabel from "@mui/material/FormControlLabel";
import Grid from "@mui/material/Grid";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import * as Yup from "yup";

import { ObjectForm } from "src/backend/components/ObjectForm";
import { ColorPicker } from "src/components/ColorPicker";

export interface CategoryFormValues {
  name: string;
  color: string;
  has_lesson: boolean;
  visible_to_students: boolean;
  students_see_subject: boolean;
  hide_details_in_review: boolean;
}

const validationSchema = Yup.object({
  name: Yup.string().required("Category name is required"),
  color: Yup.string().required("Required"),
});

export const CategoryForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  isDestroying,
  formCacheName,
}: {
  initialValues: CategoryFormValues;
  onSubmit: (values: CategoryFormValues) => void;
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
          <ColorPicker
            required
            name="color"
            label="Color"
            colorChoice={values.color}
          />
        </Grid>
        <Grid size={12}>
          <FormControlLabel
            control={
              <Checkbox
                checked={values.has_lesson}
                onChange={(_, checked) => {
                  setFieldValue("has_lesson", checked);
                  if (!checked) {
                    setFieldValue("students_see_subject", false);
                  }
                }}
              />
            }
            label="Has lesson (academic category)"
          />
        </Grid>
        <Grid size={12}>
          <FormControlLabel
            control={
              <Checkbox
                checked={values.visible_to_students}
                onChange={(_, checked) => {
                  setFieldValue("visible_to_students", checked);
                }}
              />
            }
            label="Visible to students"
          />
        </Grid>
        <Grid size={12}>
          <FormControlLabel
            control={
              <Checkbox
                checked={values.students_see_subject}
                disabled={!values.has_lesson}
                onChange={(_, checked) => {
                  setFieldValue("students_see_subject", checked);
                }}
              />
            }
            label="Students see subject"
          />
        </Grid>
        <Grid size={12}>
          <FormControlLabel
            control={
              <Checkbox
                checked={values.hide_details_in_review}
                onChange={(_, checked) => {
                  setFieldValue("hide_details_in_review", checked);
                }}
              />
            }
            label="Hide details in review"
          />
        </Grid>
      </ObjectForm>
    )}
  </Formik>
);
