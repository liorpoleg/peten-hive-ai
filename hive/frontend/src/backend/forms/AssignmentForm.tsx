import Grid from "@mui/material/Grid";
import { Formik } from "formik";
import { TextField } from "formik-mui";

import { AssignmentRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { SyntaxHighlightedField } from "src/components/SyntaxHighlightedField";

export const AssignmentForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  formCacheName,
  isDestroying,
}: {
  initialValues: AssignmentRequest;
  onSubmit: (object: AssignmentRequest) => void;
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
        name="this assignment"
        isLoading={isLoading}
      >
        <Grid size={12}>
          <SyntaxHighlightedField
            language="markdown"
            component={TextField}
            name="description"
            label="Description"
            sx={{ width: "100%" }}
            multiline
            minRows={2}
            value={values.description ?? undefined}
          />
        </Grid>
      </ObjectForm>
    )}
  </Formik>
);
