import OpenInNewIcon from "@mui/icons-material/OpenInNew";
import Divider from "@mui/material/Divider";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import InputAdornment from "@mui/material/InputAdornment";
import MenuItem from "@mui/material/MenuItem";
import { TimePicker } from "@mui/x-date-pickers/TimePicker";
import { format, parse } from "date-fns";
import { Field, Formik } from "formik";
import { CheckboxWithLabel, Select, TextField } from "formik-mui";
import * as Yup from "yup";

import {
  useCourseModulesListSuspense,
  useTagsListSuspense,
} from "src/backend/api/core";
import {
  ExerciseRequest,
  PatbasEnum,
  ExercisePreviewTypes,
  Tag,
} from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { SyntaxHighlightedField } from "src/components/SyntaxHighlightedField";
import { ModuleSelect } from "src/filters/ModuleSelect";
import { TagSelectWithManagement } from "src/filters/TagFilter";

export const ExerciseForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  formCacheName,
  isDestroying,
  extra,
}: {
  initialValues: ExerciseRequest;
  onSubmit: (object: ExerciseRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
  extra: { parentModule: number; isCreating: boolean };
}) => {
  const { data: tags } = useTagsListSuspense();

  const { data: modules } = useCourseModulesListSuspense();

  const validationSchema = Yup.object({
    name: Yup.string().required("Required"),
    order: Yup.string().required("Required"),
    autocheck_tag: Yup.string()
      .nullable()
      .test(
        "docker",
        "Docker tag may only contain lowercase letters and single underscores between them",
        (value) => !value || !/((^_)|(_$)|([^a-z_]|(.*__.*)+))/.test(value),
      )
      .max(20, "Ensure this field has no more than 20 characters"),
    expected_duration: Yup.date()
      .nullable()
      .typeError(
        "Please enter a valid date (make sure all placeholders are filled with numbers, or press backspace on all of them to remove the duration)",
      ),
  });

  const forModule = extra.isCreating
    ? extra.parentModule
    : initialValues.parent_module;

  return (
    <Formik
      initialValues={{
        ...initialValues,
        tags: initialValues.tags.reduce<Tag[]>((tagObjects, currentTag) => {
          const tagObject = tags.find((t) => t.name == currentTag);
          if (tagObject) return [...tagObjects, tagObject];
          return tagObjects;
        }, []),
        on_creation_data: JSON.stringify(initialValues.on_creation_data, null, 2),
        autocheck_tag: initialValues.autocheck_tag,
        expected_duration: initialValues.expected_duration
          ? parse<Date, Date>(
              initialValues.expected_duration,
              "HH:mm:ss",
              new Date(),
            )
          : null,
        style: initialValues.style ?? "",
        parent_module: modules.find((m) => m.id == forModule),
      }}
      validationSchema={validationSchema}
      onSubmit={(response, actions) => {
        onSubmit({
          ...response,
          tags: response.tags.map((t) => t.name),
          parent_module: extra.isCreating
            ? extra.parentModule
            : // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
              response.parent_module!.id,
          autocheck_tag: response.autocheck_tag,
          on_creation_data: response.on_creation_data
            ? JSON.parse(response.on_creation_data)
            : {},
          expected_duration: response.expected_duration
            ? format(response.expected_duration, "HH:mm:ss")
            : null,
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
        errors,
        touched,
        handleBlur,
      }) => {
        const previewTitle = values.is_lecture ? "Presentation" : "Instructions";
        return (
          <ObjectForm
            formCacheName={formCacheName}
            submitForm={submitForm}
            enabled={!isSubmitting && isValid}
            onCancel={onCancel}
            onDestroy={onDestroy}
            isDestroying={isDestroying}
            saveButtonLabel={saveButtonLabel}
            name={`${initialValues.order} - ${initialValues.name}`}
            isLoading={isLoading}
          >
            <Grid size={12}>
              <Divider
                textAlign="left"
                sx={{ color: (theme) => theme.palette.grey[500] }}
              >
                Metadata
              </Divider>
            </Grid>
            {forModule && !extra.isCreating && (
              <Grid size={12}>
                <ModuleSelect
                  value={values.parent_module ?? null}
                  setValue={(value) => setFieldValue("parent_module", value)}
                />
              </Grid>
            )}
            <Grid size={3}>
              <Field
                required
                component={TextField}
                name="order"
                label="Order"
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
              <Field
                value={values.expected_duration}
                component={TimePicker}
                views={["hours", "minutes", "seconds"]}
                name="expected_duration"
                label="Expected Duration"
                format="HH:mm:ss"
                ampm={false}
                sx={{ width: "100%" }}
                onChange={(value: Date) => setFieldValue("expected_duration", value)}
                onBlur={handleBlur}
                error={
                  touched.expected_duration && Boolean(errors.expected_duration)
                }
                slotProps={{
                  textField: {
                    helperText: errors.expected_duration,
                    FormHelperTextProps: { error: true },
                  },
                }}
              />
            </Grid>
            <Grid size={12}>
              <TagSelectWithManagement
                value={values.tags}
                setValue={(value) => setFieldValue("tags", value)}
                name="tags"
                label="Tags"
                multiple
                errors={errors.tags}
                touched={touched.tags}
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
            {extra.isCreating && (
              <Grid size={12}>
                <Field
                  component={CheckboxWithLabel}
                  name="is_lecture"
                  type="checkbox"
                  Label={{ label: "Lecture" }}
                />
              </Grid>
            )}
            <Grid size={12}>
              <Divider
                textAlign="left"
                sx={{ color: (theme) => theme.palette.grey[500] }}
              >
                {previewTitle}
              </Divider>
            </Grid>
            <Grid size={6}>
              <Field
                value={values.preview}
                component={Select}
                name="preview"
                label={`${previewTitle} Preview`}
                formControl={{
                  sx: { width: "100%" },
                  required: true,
                }}
              >
                {Object.values(ExercisePreviewTypes).map((type) => (
                  <MenuItem value={type} key={type}>
                    {type}
                  </MenuItem>
                ))}
              </Field>
            </Grid>
            <Grid size={6}>
              <Field
                component={CheckboxWithLabel}
                name="download"
                type="checkbox"
                Label={{ label: `${previewTitle} Download` }}
              />
            </Grid>
            <Grid size={12}>
              <Field
                component={TextField}
                name="style"
                label="Markdown Preview CSS File"
                sx={{ width: "100%" }}
                inputProps={{ maxLength: 100 }}
                InputProps={{
                  maxLength: 100,
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton href={`/static/${values.style}`} target="_blank">
                        <OpenInNewIcon />
                      </IconButton>
                    </InputAdornment>
                  ),
                  startAdornment: (
                    <InputAdornment position="start" sx={{ mr: 0 }}>
                      /static/
                    </InputAdornment>
                  ),
                }}
              />
            </Grid>

            {!values.is_lecture && (
              <>
                <Grid size={12}>
                  <Divider
                    textAlign="left"
                    sx={{ color: (theme) => theme.palette.grey[500] }}
                  >
                    Patbas
                  </Divider>
                </Grid>
                <Grid size={12}>
                  <Field
                    component={Select}
                    name="patbas"
                    label="Show Patbas to Students"
                    formControl={{
                      sx: { width: "100%" },
                      required: true,
                    }}
                  >
                    {Object.values(PatbasEnum).map((patbas) => (
                      <MenuItem value={patbas} key={patbas}>
                        {patbas}
                      </MenuItem>
                    ))}
                  </Field>
                </Grid>
                {values.patbas != PatbasEnum.Never && (
                  <>
                    <Grid size={6}>
                      <Field
                        value={values.patbas_preview}
                        component={Select}
                        name="patbas_preview"
                        label="Patbas Preview"
                        formControl={{
                          sx: { width: "100%" },
                          required: true,
                        }}
                      >
                        {Object.values(ExercisePreviewTypes).map((type) => (
                          <MenuItem value={type} key={type}>
                            {type}
                          </MenuItem>
                        ))}
                      </Field>
                    </Grid>
                    <Grid size={6}>
                      <Field
                        component={CheckboxWithLabel}
                        name="patbas_download"
                        type="checkbox"
                        Label={{ label: "Patbas Download" }}
                      />
                    </Grid>
                  </>
                )}
                <Grid size={12}>
                  <Divider
                    textAlign="left"
                    sx={{ color: (theme) => theme.palette.grey[500] }}
                  >
                    Automation
                  </Divider>
                </Grid>
                <Grid size={6}>
                  <Field
                    component={CheckboxWithLabel}
                    name="autodone"
                    type="checkbox"
                    Label={{ label: "Enable Autodone" }}
                  />
                </Grid>
                <Grid size={12}>
                  <SyntaxHighlightedField
                    language="json"
                    validate={(value: string) => {
                      if (!value) return;
                      try {
                        JSON.parse(value);
                      } catch {
                        return "Data must be a valid JSON object";
                      }
                    }}
                    label="On Creation Data"
                    multiline
                    component={TextField}
                    name="on_creation_data"
                    sx={{ width: "100%" }}
                    value={values.on_creation_data}
                  />
                </Grid>
                <Grid size={12}>
                  <Field
                    component={TextField}
                    name="autocheck_tag"
                    label="AutoCheck tag"
                    sx={{ width: "100%" }}
                    value={values.autocheck_tag ?? undefined}
                    inputProps={{ maxLength: 20 }}
                  />
                </Grid>
              </>
            )}
          </ObjectForm>
        );
      }}
    </Formik>
  );
};
