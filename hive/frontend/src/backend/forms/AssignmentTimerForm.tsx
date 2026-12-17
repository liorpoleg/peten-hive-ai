import Grid from "@mui/material/Grid";
import { TimePicker } from "@mui/x-date-pickers";
import { format, parse } from "date-fns";
import { Field, Formik } from "formik";
import * as Yup from "yup";

import { AssignmentRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";

export const AssignmentTimerForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  formCacheName,
}: {
  initialValues: AssignmentRequest;
  onSubmit: (object: AssignmentRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  formCacheName: string;
}) => {
  const validationSchema = Yup.object({
    timer: Yup.date()
      .nullable()
      .typeError(
        "Please enter a valid date (make sure all placeholders are filled with numbers, or press backspace on all of them to remove the duration)",
      ),
  });

  return (
    <Formik
      validationSchema={validationSchema}
      enableReinitialize
      initialValues={{
        ...initialValues,
        timer: initialValues.timer
          ? parse<Date, Date>(initialValues.timer, "HH:mm:ss", new Date())
          : null,
      }}
      onSubmit={(response, actions) => {
        onSubmit({
          ...response,
          timer: response.timer ? format(response.timer, "HH:mm:ss") : null,
        });
        actions.setSubmitting(false);
      }}
    >
      {({
        submitForm,
        isSubmitting,
        isValid,
        values,
        setFieldValue,
        handleBlur,
        touched,
        errors,
      }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          saveButtonLabel={saveButtonLabel}
          name="this assignment"
          isLoading={isLoading}
        >
          <Grid size={12}>
            <Field
              value={values.timer}
              component={TimePicker}
              views={["hours", "minutes", "seconds"]}
              name="timer"
              label="Timer"
              format="HH:mm:ss"
              ampm={false}
              sx={{ width: "100%" }}
              onChange={(value: Date) => setFieldValue("timer", value)}
              onBlur={handleBlur}
              error={touched.timer && Boolean(errors.timer)}
              slotProps={{
                textField: {
                  helperText:
                    errors.timer ??
                    "The timer will become red in the matrix when assignment work time reaches set number",
                  FormHelperTextProps: { error: !!errors.timer },
                },
                field: { clearable: true },
              }}
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
