import Button from "@mui/material/Button";
import Grid from "@mui/material/Grid";
import { Field, Form, Formik } from "formik";
import { TextField } from "formik-mui";
import { useState } from "react";
import * as Yup from "yup";

import { useManagementUsersMePartialUpdate } from "src/backend/api/core";
import { GenericError } from "src/backend/api/useFetcher";
import { ErrorPrompt } from "src/components/MessagePrompt";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const ChangePassword = ({
  onSuccess,
  onCancel,
}: {
  onSuccess: () => void;
  onCancel: () => void;
}) => {
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const updateMutation = useManagementUsersMePartialUpdate();

  const { username } = useImmutableUserData();

  const validationSchema = Yup.object({
    current_password: Yup.string().required("Please enter your current password"),
    password: Yup.string().required("Please select a new password"),
    repeat_password: Yup.string()
      .required("Please re-enter your password")
      .when("password", {
        is: (val: string) => val !== "",
        then: (schema) =>
          schema.oneOf(
            [Yup.ref("password")],
            "The passwords you entered do not match",
          ),
      }),
  });

  return (
    <Formik
      enableReinitialize
      initialValues={{
        password: "",
        repeat_password: "",
        current_password: "",
      }}
      onSubmit={(data, actions) => {
        setLoading(true);
        setMessage("");

        updateMutation.mutate(
          { data },
          {
            onError: (error) => {
              const e = error as GenericError;
              setLoading(false);
              setMessage(
                `Error: ${e.errors[0] ? e.errors[0].detail : "Unknown error"}`,
              );
            },
            onSuccess,
          },
        );
        actions.setSubmitting(false);
      }}
      validationSchema={validationSchema}
    >
      {({ submitForm, isSubmitting, isValid }) => (
        <>
          <Form noValidate>
            <Grid container spacing={2}>
              <Field
                component={TextField}
                value={username}
                name="username"
                sx={{ display: "none" }}
              />
              <Grid size={12}>
                <Field
                  component={TextField}
                  name="current_password"
                  type="password"
                  label="Current Password"
                  autoComplete="password"
                  sx={{ width: "100%" }}
                />
              </Grid>
              <Grid size={12}>
                <Field
                  component={TextField}
                  name="password"
                  type="password"
                  label="New Password"
                  autoComplete="new-password"
                  sx={{ width: "100%" }}
                />
              </Grid>
              <Grid size={12}>
                <Field
                  component={TextField}
                  name="repeat_password"
                  type="password"
                  label="Repeat New Password"
                  autoComplete="new-password"
                  sx={{ width: "100%" }}
                />
              </Grid>
              <Grid size={6}>
                <Button
                  loading={loading}
                  variant="contained"
                  onClick={submitForm}
                  disabled={isSubmitting || !isValid}
                  type="submit"
                  sx={{ width: "100%" }}
                >
                  Change Password
                </Button>
              </Grid>
              <Grid size={6}>
                <Button onClick={onCancel} variant="outlined" sx={{ width: "100%" }}>
                  Cancel
                </Button>
              </Grid>
            </Grid>
          </Form>
          <ErrorPrompt
            message={message}
            onClose={() => {
              setMessage("");
            }}
          />
        </>
      )}
    </Formik>
  );
};
