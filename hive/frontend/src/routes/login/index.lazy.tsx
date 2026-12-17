import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Grid from "@mui/material/Grid";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import { createLazyFileRoute, useNavigate } from "@tanstack/react-router";
import { Field, Form, Formik, FormikHelpers } from "formik";
import { TextField } from "formik-mui";
import { useEffect, useState } from "react";
import * as Yup from "yup";

import { useTokenCreate } from "src/backend/api/core";
import { Link } from "src/components/Links";
import { ErrorPrompt } from "src/components/MessagePrompt";
import { getTitle } from "src/utils/getTitle";

import { useAuth } from "./-components/hooks";

const Login = () => {
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const { token, setToken } = useAuth();

  const loginMutation = useTokenCreate();
  const { registered, returnUrl } = Route.useSearch();
  const navigate = useNavigate();

  useEffect(() => {
    if (token) {
      navigate({
        to: returnUrl ?? "/",
        replace: true,
      });
    }
  }, [token, returnUrl, navigate]);

  const initialValues = {
    username: registered ?? "",
    password: "",
  };

  const onSubmit = (
    {
      username,
      password,
    }: {
      username: string;
      password: string;
    },
    actions: FormikHelpers<{ username: string; password: string }>,
  ) => {
    setLoading(true);
    setMessage("");

    loginMutation.mutate(
      { data: { password, username } },
      {
        onSuccess: setToken,
        onError: (error) => {
          setMessage(error.errors[0].detail);
          setLoading(false);
        },
      },
    );
    actions.setSubmitting(false);
  };

  const validationSchema = Yup.object({
    username: Yup.string().required("Please enter your username"),
    password: Yup.string().required("Please enter your password"),
  });

  useEffect(() => {
    document.title = getTitle("Login");
  }, []);

  return (
    <Box display="flex" justifyContent="center">
      <Paper
        sx={{ py: 2, px: 4, mt: 8, width: 400, alignContent: "center" }}
        elevation={3}
      >
        <Typography textAlign="center" variant="h3">
          Login
        </Typography>

        <Formik
          enableReinitialize
          initialValues={initialValues}
          onSubmit={onSubmit}
          validationSchema={validationSchema}
          validateOnBlur={false}
        >
          {({ submitForm, isSubmitting, isValid }) => (
            <>
              <Form noValidate>
                <Grid container spacing={2} sx={{ mb: 2, mt: 1 }}>
                  {registered && (
                    <Grid size={12}>
                      <Alert severity="success">
                        Successfully registered, please log in!
                      </Alert>
                    </Grid>
                  )}
                  <Grid size={12}>
                    <Field
                      component={TextField}
                      autoFocus={!registered}
                      name="username"
                      type="text"
                      label="Username"
                      autoComplete="username"
                      sx={{ width: "100%" }}
                    />
                  </Grid>
                  <Grid size={12}>
                    <Field
                      component={TextField}
                      autoFocus={!!registered}
                      name="password"
                      type="password"
                      label="Password"
                      autoComplete="password"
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
                      Login
                    </Button>
                  </Grid>
                  {import.meta.env.HIVE_ENABLE_REGISTRATION == "True" && (
                    <Grid size={12}>
                      Don&apos;t have an account?{" "}
                      <Link to="/login/register">Sign Up</Link>
                    </Grid>
                  )}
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

export const Route = createLazyFileRoute("/login/")({
  component: Login,
});
