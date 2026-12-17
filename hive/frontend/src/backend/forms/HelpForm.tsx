import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import { Field, Formik } from "formik";
import { Select, TextField } from "formik-mui";

import {
  HelpTypeEnum,
  VisibilityEnum,
  PatchedHelpRequest,
} from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";

export const HelpForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  formCacheName,
  isDestroying,
}: {
  initialValues: PatchedHelpRequest;
  onSubmit: (object: PatchedHelpRequest) => void;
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
    {({ values, submitForm, isSubmitting, isValid, handleChange }) => (
      <ObjectForm
        formCacheName={formCacheName}
        submitForm={submitForm}
        enabled={!isSubmitting && isValid}
        onCancel={onCancel}
        onDestroy={onDestroy}
        isDestroying={isDestroying}
        saveButtonLabel={saveButtonLabel}
        name={values.help_type == HelpTypeEnum.Chat ? "this chat" : "this help"}
        isLoading={isLoading}
      >
        <Grid size={12}>
          <Field
            component={TextField}
            name="title"
            label="Title"
            sx={{ width: "100%" }}
            inputProps={{ maxLength: 30 }}
          />
        </Grid>
        {values.help_type == HelpTypeEnum.Chat && (
          <Grid size={12}>
            <Field
              component={Select}
              name="visibility"
              label="Visibility"
              value={values.visibility}
              onChange={handleChange}
              formControl={{
                sx: { width: "100%" },
                required: true,
              }}
            >
              {Object.entries(VisibilityEnum).map(([key, value]) => (
                <MenuItem key={key} value={value}>
                  {value}
                </MenuItem>
              ))}
            </Field>
          </Grid>
        )}
      </ObjectForm>
    )}
  </Formik>
);
