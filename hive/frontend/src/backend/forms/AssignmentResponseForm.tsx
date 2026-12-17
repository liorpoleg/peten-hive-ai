import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import FormControlLabel from "@mui/material/FormControlLabel";
import FormGroup from "@mui/material/FormGroup";
import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import Radio from "@mui/material/Radio";
import { useTheme } from "@mui/material/styles";
import Typography from "@mui/material/Typography";
import useMediaQuery from "@mui/material/useMediaQuery";
import { FastField, Field, Formik } from "formik";
import { CheckboxWithLabel, RadioGroup, Select, TextField } from "formik-mui";
import { Fragment, useEffect, useRef, useState } from "react";
import * as Yup from "yup";

import {
  useCourseExercisesFieldsList,
  useCourseExercisesFieldsListWithTopResultsRetrieve,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import {
  AssignmentResponseRequest,
  AssignmentResponseTypeEnum,
  FormField,
  FormFieldTopResponse,
  FormFieldTypeEnum,
  GenderEnum,
} from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { AutocompleteSyntaxHighlightedField } from "src/components/AutocompleteSyntaxHighlightedField";
import { FileUploadButton } from "src/components/FileUploadButton";
import { Markdown } from "src/components/Markdown";
import { TitleStack } from "src/components/TitleStack";
import { AssignmentStatusIcon } from "src/routes/course/-components/assignments/AssignmentStatusIcon";
import {
  checkAssignmentResponseTypeNames,
  hanichAssignmentResponseTypeNames,
  segelAssignmentResponseTypeNames,
} from "src/routes/course/-components/assignments/utils";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

const FieldInput = ({
  field,
  value,
  setFieldValue,
}: {
  field: FormFieldTopResponse | FormField;
  value?: string;
  setFieldValue: (value: string) => void;
}) => {
  const field_name = `contents.${field.id}`;
  const opacity = field.segel_only ? 0.25 : 1;
  const ref = useRef<HTMLSpanElement>(null);
  const [alignment, setAlignment] = useState<"left" | "right">("left");
  useEffect(() => {
    if (ref.current) {
      setAlignment(
        getComputedStyle(ref.current).direction == "rtl" ? "right" : "left",
      );
    }
  }, [field.name]);

  const hasLimit = (value: number | null | undefined): value is number =>
    value !== null && value !== undefined;

  const showLimits = hasLimit(field.lower_limit) || hasLimit(field.upper_limit);

  return (
    <Fragment key={field.id}>
      <Grid size={12} style={{ textAlign: alignment }}>
        <Typography
          variant="h5"
          sx={{
            opacity,
          }}
          ref={ref}
        >
          {field.name}
          {field.segel_only && (
            <>
              &nbsp;<i>(Segel Only)</i>
            </>
          )}
          {field.required && field.has_value && <i style={{ color: "red" }}> *</i>}
        </Typography>
        {field.description && (
          <Markdown
            sx={{
              fontStyle: "italic",
              opacity,
            }}
          >
            {field.description}
          </Markdown>
        )}
        {field.has_value && field.type == FormFieldTypeEnum.number && showLimits && (
          <i
            dir="auto"
            style={{
              color: "darkgrey",
              opacity,
            }}
          >
            {hasLimit(field.lower_limit) && hasLimit(field.upper_limit)
              ? `(${field.lower_limit} to ${field.upper_limit})`
              : hasLimit(field.upper_limit)
                ? `(Up to ${field.upper_limit})`
                : hasLimit(field.lower_limit)
                  ? `(Over ${field.lower_limit})`
                  : ""}
          </i>
        )}
        {field.has_value && (
          <>
            <Box sx={{ mt: 1 }} />
            {field.type == FormFieldTypeEnum.text ? (
              <AutocompleteSyntaxHighlightedField
                value={value}
                required={field.required}
                name={field_name}
                fullWidth
                multiline
                minRows={5}
                language="markdown"
                fast
                options={"top_responses" in field ? field.top_responses : []}
                setValue={(value) => {
                  setFieldValue(value);
                }}
              />
            ) : field.type == FormFieldTypeEnum.number ? (
              <FastField
                InputProps={{
                  inputProps: {
                    min: field.lower_limit,
                    max: field.upper_limit,
                  },
                }}
                value={value}
                required={field.required}
                name={field_name}
                component={TextField}
                type="number"
              />
            ) : field.type == FormFieldTypeEnum.multiple ? (
              <Box
                sx={{
                  "& .MuiFormControlLabel-root": {
                    flexDirection: alignment == "right" ? "row-reverse" : "row",
                  },
                }}
              >
                <FastField
                  name={field_name}
                  component={RadioGroup}
                  value={value ?? ""}
                >
                  {field.choices?.map((name, index) => (
                    <FormControlLabel
                      value={index}
                      control={<Radio />}
                      label={name}
                      // name isn't unique so we have to use index
                      // eslint-disable-next-line react/no-array-index-key
                      key={index}
                    />
                  ))}
                </FastField>
              </Box>
            ) : (
              <Box
                sx={{
                  "& .MuiFormControlLabel-root": {
                    flexDirection: alignment == "right" ? "row-reverse" : "row",
                  },
                }}
              >
                <FormGroup>
                  {field.choices?.map((name, index) => (
                    <FastField
                      component={CheckboxWithLabel}
                      type="checkbox"
                      name={field_name}
                      Label={{ label: name }}
                      // name isn't unique so we have to use index
                      // eslint-disable-next-line react/no-array-index-key
                      key={index}
                      value={index}
                      checked={value?.includes(index.toString())}
                    />
                  ))}
                </FormGroup>
              </Box>
            )}
          </>
        )}
      </Grid>
    </Fragment>
  );
};

const getAssignmentValidationSchema = (fields: FormField[]) => ({
  contents: Yup.object().shape(
    Object.assign(
      {},
      ...fields
        .filter((f) => f.has_value)
        .map((field) => {
          const value =
            field.type == FormFieldTypeEnum.number
              ? Yup.number()
                  .integer("Please enter an integer")
                  .typeError("Please enter an integer")
              : field.type == FormFieldTypeEnum.multiResponse
                ? Yup.array().of(
                    Yup.number()
                      .integer("Please enter an integer")
                      .typeError("Please enter an integer"),
                  )
                : Yup.string().typeError("Please enter a string");
          const min =
            field.type == FormFieldTypeEnum.number && field.lower_limit
              ? value.min(
                  field.lower_limit,
                  `Please enter an integer greater than or equal to ${field.lower_limit}`,
                )
              : value;
          const max =
            field.type == FormFieldTypeEnum.number && field.upper_limit
              ? min.max(
                  field.upper_limit,
                  `Please enter an integer less than or equal to ${field.upper_limit}`,
                )
              : min;
          const required = field.required ? max.required("Required") : max;
          return { [field.id]: required };
        }),
    ),
  ),
});

export const AssignmentResponseForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  isDestroying,
  extra,
  formCacheName,
}: {
  initialValues: AssignmentResponseRequest;
  onSubmit: (object: AssignmentResponseRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  extra: {
    exercise: number;
    isCreating: boolean;
    userClearance?: Clearance;
    gender?: GenderEnum;
    notify?: { currentlyAssigned: boolean; classes: number[] };
  };
  formCacheName: string;
}) => {
  const { isChecker } = useImmutableUserData();

  const theme = useTheme();
  const isSm = useMediaQuery(theme.breakpoints.down("md"));

  const { data: fieldsWithTop } = useCourseExercisesFieldsListWithTopResultsRetrieve(
    extra.exercise,
    { query: { enabled: isChecker, placeholderData: [] } },
  );

  const { data: fieldsWithoutTop } = useCourseExercisesFieldsList(extra.exercise, {
    query: { enabled: !isChecker, placeholderData: [] },
  });

  const fields = (isChecker ? fieldsWithTop : fieldsWithoutTop) ?? [];

  const isCheckerResponse =
    isChecker &&
    (extra.isCreating ||
      (extra.userClearance && extra.userClearance > Clearance.Hanich));

  const currentFields = fields.filter((field) =>
    isCheckerResponse ? field.staff_responses : field.hanich_responses,
  );

  const validationSchema = Yup.object(getAssignmentValidationSchema(currentFields));

  // content from the backend is in a {content: string, field: number}[] format.
  // This is not good for formik, so change it to {[key:number]: string} instead.
  // Also, if the field is a multiple choice field, split the content into an array.
  const calculatedValues = {
    ...initialValues,
    contents: Object.assign(
      {},
      ...initialValues.contents.map((content) => {
        const field = currentFields.find((f) => f.id == content.field);
        if (field?.type == FormFieldTypeEnum.multiResponse) {
          return {
            [content.field]: content.content.split(","),
          };
        }
        return {
          [content.field]: content.content,
        };
      }),
    ) as Record<number, string>,
  };

  return (
    <Formik
      enableReinitialize
      initialValues={calculatedValues}
      validationSchema={validationSchema}
      onSubmit={(response, actions) => {
        // Change content back to backend format (see comment above)
        const calculatedValues = {
          ...response,
          contents: Object.entries(response.contents)
            .map(([key, value]) => ({
              field: parseInt(key.toString()),
              content: Array.isArray(value) ? value.join(",") : value.toString(),
            }))
            .filter(
              (field) =>
                !!field.content &&
                currentFields.find((f) => f.id == field.field && f.has_value),
            ),
        };
        onSubmit(calculatedValues);
        actions.setSubmitting(false);
      }}
    >
      {({ submitForm, setFieldValue, values, isValid, isSubmitting }) => {
        const submitFormCallback = () =>
          submitForm().then(async () => {
            await setFieldValue("file", null);
            await setFieldValue("file_name", "");
          });
        return (
          <ObjectForm
            formCacheName={formCacheName}
            submitForm={submitFormCallback}
            enabled={!isSubmitting && isValid}
            onCancel={onCancel}
            onDestroy={onDestroy}
            isDestroying={isDestroying}
            saveButtonLabel={saveButtonLabel}
            name="this response"
            noSubmit
            isLoading={isLoading}
            customButtons={
              !extra.isCreating || extra.notify ? (
                <Grid size="grow">
                  <Button
                    loading={isLoading}
                    disabled={isSubmitting || !isValid}
                    onClick={() => {
                      if (extra.notify) {
                        setFieldValue(
                          "response_type",
                          AssignmentResponseTypeEnum.Comment,
                        );
                        setFieldValue(
                          "currently_assigned",
                          extra.notify.currentlyAssigned,
                        );
                        setFieldValue("classes", extra.notify.classes);
                      }
                      submitFormCallback();
                    }}
                    variant="contained"
                    color="primary"
                    sx={{ width: "100%" }}
                  >
                    {saveButtonLabel}
                  </Button>
                </Grid>
              ) : (
                <>
                  {(isChecker
                    ? segelAssignmentResponseTypeNames
                    : hanichAssignmentResponseTypeNames
                  ).map((name) => (
                    <Grid size="grow" key={name} sx={{ color: "white" }}>
                      <Button
                        loading={isLoading}
                        disabled={isSubmitting || !isValid}
                        onClick={() => {
                          setFieldValue("response_type", name);
                          submitFormCallback();
                        }}
                        variant="contained"
                        color="inherit"
                        sx={{
                          width: "100%",
                          backgroundColor: (theme) => theme.palette.grey[900],
                          "&:hover": {
                            backgroundColor: (theme) => theme.palette.grey[700],
                          },
                        }}
                        startIcon={<AssignmentStatusIcon status={name} />}
                      >
                        {name == AssignmentResponseTypeEnum.Work_In_Progress && isSm
                          ? "WIP"
                          : name}
                      </Button>
                    </Grid>
                  ))}
                </>
              )
            }
          >
            {isCheckerResponse && (
              <Grid size={12}>
                <Field
                  component={CheckboxWithLabel}
                  name="dear_student"
                  type="checkbox"
                  Label={{
                    label:
                      extra.gender == GenderEnum.Female
                        ? "חניכה יקרה,"
                        : extra.gender == GenderEnum.NonBinary
                          ? "חניכ.ה יקר.ה,"
                          : "חניך יקר,",
                  }}
                />
              </Grid>
            )}
            <Grid size={12}>
              <Grid container spacing={2}>
                {currentFields.map((field) => (
                  <FieldInput
                    field={field}
                    key={field.id}
                    value={values.contents[field.id] ?? ""}
                    setFieldValue={(value) =>
                      setFieldValue(`contents.${field.id}`, value)
                    }
                  />
                ))}
              </Grid>
            </Grid>
            {isChecker && (
              <Grid size={4}>
                <Field
                  component={CheckboxWithLabel}
                  name="segel_only"
                  type="checkbox"
                  Label={{ label: "Hide from students" }}
                />
              </Grid>
            )}

            {isCheckerResponse ? (
              <Grid size={4}>
                <Field
                  component={CheckboxWithLabel}
                  name="hide_checker_name"
                  type="checkbox"
                  Label={{ label: "Hide checker name" }}
                />
              </Grid>
            ) : (
              <Grid size={8} />
            )}

            <Grid size={4}>
              <Field
                component={FileUploadButton}
                filename={values.file_name}
                file={values.file}
                setFile={(file?: Blob) => setFieldValue("file", file)}
                setFilename={(filename?: string) =>
                  setFieldValue("file_name", filename)
                }
              />
            </Grid>

            {!extra.isCreating && (
              <Grid size={12}>
                <Field
                  component={Select}
                  name="response_type"
                  formControl={{
                    sx: { width: "100%" },
                    size: "small",
                  }}
                >
                  {(isCheckerResponse
                    ? checkAssignmentResponseTypeNames
                    : hanichAssignmentResponseTypeNames
                  ).map((type) => (
                    <MenuItem key={type} value={type}>
                      <TitleStack>
                        <Box sx={{ display: "inline-flex", pr: 0.5 }}>
                          <AssignmentStatusIcon
                            status={type as AssignmentResponseTypeEnum}
                          />
                        </Box>
                        {type}
                      </TitleStack>
                    </MenuItem>
                  ))}
                </Field>
              </Grid>
            )}
          </ObjectForm>
        );
      }}
    </Formik>
  );
};
