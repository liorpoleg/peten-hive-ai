import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import { createLazyFileRoute, useNavigate } from "@tanstack/react-router";
import { Field, Form, Formik } from "formik";
import { Select, TextField } from "formik-mui";
import { useEffect, useState } from "react";
import * as Yup from "yup";

import { useManagementRegisterCreate } from "src/backend/api/core";
import { GenderEnum, RegisterCourseUserRequest } from "src/backend/api/core.schemas";
import { GenericError } from "src/backend/api/useFetcher";
import { Link } from "src/components/Links";
import { ErrorPrompt } from "src/components/MessagePrompt";
import { getTitle } from "src/utils/getTitle";

const Register = () => {
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const registerMutation = useManagementRegisterCreate();

  const validationSchema = Yup.object({
    secret: Yup.string().required(
      "A registration secret must be provided, contact the course staff if you did not receive one",
    ),
    username: Yup.string().required("Please select a username"),
    first_name: Yup.string().required("Please enter your first name"),
    last_name: Yup.string().required("Please enter your last name"),
    password: Yup.string().required("Please select a password"),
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

  if (import.meta.env.HIVE_ENABLE_REGISTRATION != "True")
    navigate({ to: "/login", replace: true });

  useEffect(() => {
    document.title = getTitle("Register");
  }, []);

  return (
    <Box display="flex" justifyContent="center">
      <Paper
        sx={{ py: 2, px: 4, mt: 8, width: 400, alignContent: "center" }}
        elevation={3}
      >
        <Typography textAlign="center" variant="h3">
          Sign Up
        </Typography>
        <Formik
          enableReinitialize
          initialValues={
            {
              secret: "",
              first_name: "",
              last_name: "",
              gender: GenderEnum.Male,
              username: "",
              password: "",
              repeat_password: "",
            } as RegisterCourseUserRequest
          }
          onSubmit={(data: RegisterCourseUserRequest, actions) => {
            setLoading(true);
            setMessage("");

            registerMutation.mutate(
              { data },
              {
                onError: (error) => {
                  const e = error as GenericError;
                  setLoading(false);
                  setMessage(`Error: ${e.errors[0].detail}`);
                },
                onSuccess: (registered) => {
                  navigate({
                    to: "/login",
                    search: {
                      returnUrl: undefined,
                      registered: registered.username,
                    },
                  });
                },
              },
            );
            actions.setSubmitting(false);
          }}
          validationSchema={validationSchema}
        >
          {({ submitForm, isSubmitting, isValid }) => (
            <>
              <Form noValidate>
                <Grid container spacing={2} sx={{ mb: 2, mt: 1 }}>
                  <Grid size={12}>
                    <Field
                      component={TextField}
                      name="secret"
                      type="password"
                      label="Registration Secret"
                      sx={{ width: "100%" }}
                    />
                  </Grid>
                  <Grid size={6}>
                    <Field
                      component={TextField}
                      name="first_name"
                      type="text"
                      label="First Name"
                      sx={{ width: "100%" }}
                    />
                  </Grid>
                  <Grid size={6}>
                    <Field
                      component={TextField}
                      name="last_name"
                      type="text"
                      label="Last Name"
                      sx={{ width: "100%" }}
                    />
                  </Grid>
                  <Grid size={12}>
                    <Field
                      required
                      component={Select}
                      name="gender"
                      label="Gender"
                      formControl={{ sx: { width: "100%" } }}
                    >
                      {Object.values(GenderEnum).map((gender) => (
                        <MenuItem key={gender} value={gender}>
                          {gender}
                        </MenuItem>
                      ))}
                    </Field>
                  </Grid>
                  <Grid size={12}>
                    <Field
                      component={TextField}
                      name="username"
                      type="text"
                      label="Username"
                      autoComplete="new-username"
                      sx={{ width: "100%" }}
                    />
                  </Grid>
                  <Grid size={12}>
                    <Field
                      component={TextField}
                      name="password"
                      type="password"
                      label="Password"
                      autoComplete="new-password"
                      sx={{ width: "100%" }}
                    />
                  </Grid>
                  <Grid size={12}>
                    <Field
                      component={TextField}
                      name="repeat_password"
                      type="password"
                      label="Repeat Password"
                      autoComplete="new-password"
                      sx={{ width: "100%" }}
                    />
                  </Grid>

                  <Grid size={12}>
                    <Button
                      loading={loading}
                      variant="contained"
                      onClick={submitForm}
                      disabled={isSubmitting || !isValid}
                      type="submit"
                      sx={{ width: "100%", py: 2 }}
                    >
                      Register
                    </Button>
                  </Grid>
                  <Grid size={12}>
                    Already have an account? <Link to="/login">Log In</Link>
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
      </Paper>
    </Box>
  );
};
export const Route = createLazyFileRoute("/login/register")({
  component: Register,
});
