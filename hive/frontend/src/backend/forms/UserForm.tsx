import HelpIcon from "@mui/icons-material/Help";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import FormHelperText from "@mui/material/FormHelperText";
import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { Field, Formik } from "formik";
import { TextField, Select, CheckboxWithLabel } from "formik-mui";
import _ from "lodash";
import { useState } from "react";
import * as Yup from "yup";

import {
  useCourseProgramsListSuspense,
  useManagementClassesListSuspense,
  useManagementUsersListSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import {
  Class,
  ClearanceEnum,
  CourseUser,
  CourseUserRequest,
  GenderEnum,
} from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { CustomAvatar, DefaultAvatar, ImageAvatar } from "src/components/Avatar";
import { FileUploadButton } from "src/components/FileUploadButton";
import { ErrorPrompt } from "src/components/MessagePrompt";
import { ObjectSelect } from "src/components/ObjectSelect";
import { SyntaxHighlightedField } from "src/components/SyntaxHighlightedField";
import { TitleStack } from "src/components/TitleStack";
import { ClassSelect } from "src/filters/ClassFilter";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { avatarColor } from "src/utils/userColors";

export const UserForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  isDestroying,
  isCreating,
  formCacheName,
  extra,
}: {
  initialValues: CourseUserRequest;
  onSubmit: (object: CourseUserRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  isCreating?: boolean;
  formCacheName: string;
  extra?: { id: number };
}) => {
  const { isAdmin, username: meUsername } = useImmutableUserData();

  const { data: programs } = useCourseProgramsListSuspense();

  const { data: classes } = useManagementClassesListSuspense();

  const { data: users } = useManagementUsersListSuspense({});

  const [errorMessage, setErrorMessage] = useState("");

  const [me, others] = _.partition(
    users.filter(
      ({ clearance }) =>
        // only admin and segel can be mentors
        clearance === Clearance.Admin || clearance === Clearance.Segel,
    ),
    (user) => user.username === meUsername,
  );
  const possibleMentorsDisplay = [...me, ...others];

  const validationSchema = Yup.object({
    number: Yup.string()
      .nullable()
      .matches(/^[0-9]+$/, {
        message: "Program must be number",
        excludeEmptyString: true,
      }),
    username: Yup.string().required("Please set username"),
    password: isCreating
      ? Yup.string().required("Please set password")
      : Yup.string(),
    program: Yup.string()
      .nullable()
      .matches(/^[0-9]+$/, {
        message: "Program must be number",
        excludeEmptyString: true,
      }),
  }).test({
    name: "hanichRequiredFields",
    test(values) {
      if (
        (values as CourseUserRequest).clearance != Clearance.Hanich ||
        (values.number && values.program)
      )
        return true;
      return new Yup.ValidationError([
        // `this` is for Yup and not the component
        // eslint-disable-next-line react/no-this-in-sfc
        this.createError({
          path: "clearance",
          message: "If clearance is Hanich, program and number must be specified",
        }),
        // `this` is for Yup and not the component
        // eslint-disable-next-line react/no-this-in-sfc
        this.createError({
          path: "program",
          message: "Program must be specified for Hanich",
        }),
        // `this` is for Yup and not the component
        // eslint-disable-next-line react/no-this-in-sfc
        this.createError({
          path: "number",
          message: "Number must be specified for Hanich",
        }),
      ]);
    },
  });
  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        queue: undefined,
        user_queue: undefined,
        mentor: initialValues.mentor
          ? users.find((u) => u.id == initialValues.mentor)
          : undefined,
        classes: initialValues.classes
          ? initialValues.classes.reduce<Class[]>((classrooms, currentClass) => {
              const classroom = classes.find((c) => c.id == currentClass);
              if (classroom) return [...classrooms, classroom];
              return classrooms;
            }, [])
          : [],
        mentees: initialValues.mentees.reduce<CourseUser[]>(
          (mentees, currentMentee) => {
            const mentee = users.find((m) => m.id == currentMentee);
            if (mentee) return [...mentees, mentee];
            return mentees;
          },
          [],
        ),
      }}
      validationSchema={validationSchema}
      onSubmit={(response, actions) => {
        const removeClearanceIfNotAdminResponse = isAdmin
          ? {
              ...response,
              mentees: response.mentees.map((m: CourseUser) => m.id),
            }
          : {
              ...response,
              clearance: undefined,
            };
        const removeHanichOnlyFields =
          response.clearance == Clearance.Hanich
            ? {
                ...removeClearanceIfNotAdminResponse,
                classes: response.classes.map((c: Class) => c.id),
                mentor: response.mentor ? response.mentor.id : null,
              }
            : {
                ...removeClearanceIfNotAdminResponse,
                program: null,
                number: null,
                classes: undefined,
                checkers_brief: "",
                mentor: undefined,
                teacher: false,
              };
        onSubmit(removeHanichOnlyFields as CourseUserRequest);
        actions.setSubmitting(false);
      }}
    >
      {({
        submitForm,
        isSubmitting,
        isValid,
        values,
        touched,
        errors,
        setFieldValue,
      }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          onDestroy={isAdmin ? onDestroy : undefined}
          isDestroying={isDestroying}
          saveButtonLabel={saveButtonLabel}
          name={`${initialValues.first_name ?? ""} ${initialValues.last_name ?? ""}`}
          isLoading={isLoading}
        >
          {isAdmin && initialValues.clearance != Clearance.Hanich && (
            <Grid size={12}>
              <Field
                required
                component={Select}
                name="clearance"
                label="Clearance"
                formControl={{ sx: { width: "100%" } }}
              >
                <MenuItem value={Clearance.Checker}>Checker</MenuItem>
                <MenuItem value={Clearance.Segel}>Segel</MenuItem>
                <MenuItem value={Clearance.Admin}>Admin</MenuItem>
              </Field>
            </Grid>
          )}

          <Grid size={12}>
            <Field
              required
              component={TextField}
              name="username"
              label="Username"
              sx={{ width: "100%" }}
              inputProps={{
                autoComplete: "off",
              }}
            />
          </Grid>

          {isAdmin && (
            <>
              <Grid size={12}>
                <Field
                  required={isCreating}
                  component={TextField}
                  name="password"
                  label="Password"
                  type="password"
                  sx={{ width: "100%" }}
                  inputProps={{
                    autoComplete: "new-password",
                  }}
                />
              </Grid>
              {values.clearance == Clearance.Hanich && (
                <Grid size={12}>
                  <Field
                    value={values.program ?? ""}
                    component={Select}
                    name="program"
                    label="Program"
                    formControl={{
                      sx: { width: "100%" },
                      required:
                        values.clearance == (Clearance.Hanich as ClearanceEnum),
                    }}
                  >
                    <MenuItem value="">
                      <i>(None)</i>
                    </MenuItem>
                    {programs.map((program) => (
                      <MenuItem value={program.id} key={program.id}>
                        {program.name}
                      </MenuItem>
                    ))}
                  </Field>
                </Grid>
              )}

              {(values.clearance == Clearance.Admin ||
                values.clearance == Clearance.Segel) && (
                <Grid size={12}>
                  <ObjectSelect
                    objects={users.filter((u) => u.clearance == Clearance.Hanich)}
                    objectToString={(option) => option.display_name}
                    value={values.mentees}
                    setValue={(value) => setFieldValue("mentees", value)}
                    name="mentees"
                    label="Mentees"
                    errors={errors.mentees}
                    touched={touched.mentees}
                    multiple
                  />
                </Grid>
              )}
            </>
          )}

          <Grid size={6}>
            <Field
              component={TextField}
              name="first_name"
              label="First Name"
              sx={{ width: "100%" }}
            />
          </Grid>
          <Grid size={6}>
            <Field
              component={TextField}
              name="last_name"
              label="Last Name"
              sx={{ width: "100%" }}
            />
          </Grid>
          {values.clearance == Clearance.Hanich && (
            <Grid size={6}>
              <Field
                component={TextField}
                value={values.number ?? ""}
                required
                type="number"
                name="number"
                label="Number"
                sx={{ width: "100%" }}
              />
            </Grid>
          )}
          <Grid size={6}>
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
          {values.clearance == Clearance.Hanich && (
            <>
              <Grid size={12}>
                <SyntaxHighlightedField
                  language="markdown"
                  name="checkers_brief"
                  label="Checker's Brief"
                  multiline
                  minRows={5}
                  fullWidth
                  value={values.checkers_brief}
                  component={TextField}
                />
              </Grid>
              <Grid size={12}>
                <ObjectSelect
                  objects={possibleMentorsDisplay}
                  objectToString={(option) => option.display_name}
                  value={values.mentor ?? null}
                  setValue={(value) => setFieldValue("mentor", value)}
                  name="mentor"
                  label="Mentor"
                  errors={errors.mentor}
                  touched={touched.mentor}
                  customRender={(item) => (
                    <Typography
                      sx={{
                        fontWeight:
                          item.username === meUsername ? "bold" : undefined,
                      }}
                    >
                      {item.display_name}
                    </Typography>
                  )}
                />
              </Grid>
              <Grid size={12}>
                <ClassSelect
                  objects={classes}
                  value={values.classes}
                  setValue={(value) => setFieldValue("classes", value)}
                  name="classes"
                  label="Classes"
                  multiple
                  errors={errors.classes}
                  touched={touched.classes}
                />
              </Grid>
            </>
          )}
          <Grid size={values.clearance == Clearance.Hanich ? 12 : 6}>
            <Box>
              <Field
                component={FileUploadButton}
                allowed={["png", "jpg", "jpeg"]}
                filename={values.avatar_filename}
                file={values.avatar}
                setFile={(file?: Blob) => setFieldValue("avatar", file)}
                setFilename={(filename?: string) =>
                  setFieldValue("avatar_filename", filename)
                }
                preview={
                  <Avatar
                    sx={{
                      backgroundColor: avatarColor(values.gender, values.clearance),
                    }}
                  >
                    {values.avatar && values.avatar_filename ? (
                      <ImageAvatar image={values.avatar as unknown as string} />
                    ) : extra?.id &&
                      initialValues.avatar_filename &&
                      values.avatar_filename ? (
                      <CustomAvatar id={extra.id} />
                    ) : (
                      <DefaultAvatar
                        gender={values.gender}
                        clearance={values.clearance}
                      />
                    )}
                  </Avatar>
                }
                label="Upload Avatar"
                limit={1000000}
              />
            </Box>
            {values.clearance == Clearance.Hanich && (
              <FormHelperText>
                Note: This will be visible to staff members only
              </FormHelperText>
            )}
          </Grid>

          {values.clearance == Clearance.Hanich && (
            <Grid size={12}>
              <Field
                component={CheckboxWithLabel}
                Label={{
                  label: (
                    <Tooltip title="Teachers are Hanich users (they cannot access matrixes, and can be assigned items), but they can access kiosk mode, all schedule days, and presentation notes and fullscreen. This can be useful if you are uncomfortable opening Segel Hive when presenting using Hive Markdown Lectures in the class or showing the schedule, and also for checking how students will see other days.">
                      <Box>
                        <TitleStack>
                          <Box>Teacher</Box>
                          <HelpIcon />
                        </TitleStack>
                      </Box>
                    </Tooltip>
                  ),
                }}
                name="teacher"
                type="checkbox"
              />
            </Grid>
          )}

          <ErrorPrompt
            message={errorMessage}
            onClose={() => {
              setErrorMessage("");
            }}
          />
        </ObjectForm>
      )}
    </Formik>
  );
};
