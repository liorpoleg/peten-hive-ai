import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import { Field, Formik } from "formik";
import { Select, TextField } from "formik-mui";
import * as Yup from "yup";

import { useCourseProgramsListSuspense } from "src/backend/api/core";
import { SubjectRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { ColorPicker } from "src/components/ColorPicker";
import { SyntaxHighlightedField } from "src/components/SyntaxHighlightedField";

export const SubjectForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  formCacheName,
  isDestroying,
}: {
  initialValues: SubjectRequest;
  onSubmit: (object: SubjectRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
}) => {
  const { data: programs } = useCourseProgramsListSuspense();

  const validationSchema = Yup.object({
    name: Yup.string().required("Required"),
    symbol: Yup.string().required("Required"),
    parent_program: Yup.number().required("Required"),
  });

  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        parent_program: initialValues.parent_program
          ? initialValues.parent_program
          : programs[0].id,
      }}
      validationSchema={validationSchema}
      onSubmit={(response, actions) => {
        onSubmit({ ...response });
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
          name={`${initialValues.symbol}. ${initialValues.name}`}
          isLoading={isLoading}
        >
          <Grid size={12}>
            <Field
              value={values.parent_program}
              component={Select}
              name="parent_program"
              label="Program"
              formControl={{
                sx: { width: "100%" },
                required: true,
              }}
            >
              {programs.map((program) => (
                <MenuItem value={program.id} key={program.id}>
                  {program.name}
                </MenuItem>
              ))}
            </Field>
          </Grid>
          <Grid size={3}>
            <Field
              required
              component={TextField}
              name="symbol"
              label="Symbol"
              sx={{ width: "100%" }}
            />
          </Grid>
          <Grid size={9}>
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
            <SyntaxHighlightedField
              language="markdown"
              name="segel_brief"
              label="Segel's Brief"
              multiline
              minRows={2}
              fullWidth
              value={values.segel_brief}
              component={TextField}
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
