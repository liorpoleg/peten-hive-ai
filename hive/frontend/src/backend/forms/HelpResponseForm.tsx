import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Collapse from "@mui/material/Collapse";
import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import Typography from "@mui/material/Typography";
import { Field, Formik } from "formik";
import { CheckboxWithLabel, Select } from "formik-mui";
import { useState } from "react";

import { useHelpTopResponsesList } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import {
  GenderEnum,
  HelpResponseRequest,
  HelpResponseTypeEnum,
} from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { AutocompleteSyntaxHighlightedField } from "src/components/AutocompleteSyntaxHighlightedField";
import { ExpandIcon } from "src/components/ExpandIcon";
import { FileUploadButton } from "src/components/FileUploadButton";
import { TitleStack } from "src/components/TitleStack";
import { HelpStatusIcon } from "src/routes/(help)/-components/HelpStatusIcon";
import { helpRespondTypeNames } from "src/routes/(help)/-components/utils";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { DraftHelpReplyButton } from "./DraftHelpReplyButton";

export const HelpResponseForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  onDestroy,
  isDestroying,
  extra,
  formCacheName,
  saveButtonLabel,
}: {
  initialValues: HelpResponseRequest;
  onSubmit: (object: HelpResponseRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  onDestroy?: () => void;
  isDestroying?: boolean;
  extra: {
    types: HelpResponseTypeEnum[];
    extraTypes?: HelpResponseTypeEnum[];
    isCreating: boolean;
    userClearance?: Clearance;
    parentId?: number;
    gender?: GenderEnum;
    aiDraftEligible?: boolean;
  };
  formCacheName: string;
  saveButtonLabel: string;
}) => {
  const { isChecker } = useImmutableUserData();

  const isCheckerResponse =
    isChecker &&
    (extra.isCreating ||
      (extra.userClearance && extra.userClearance > Clearance.Hanich));

  const { data } = useHelpTopResponsesList(extra.parentId ?? 0, {
    query: { enabled: isChecker && !!extra.parentId, placeholderData: [] },
  });
  const topResponses = data?.map((r) => r.contents).filter((c) => !!c) as string[];

  const [expanded, setExpanded] = useState(false);

  const handleExpandClick = () => {
    setExpanded(!expanded);
  };
  return (
    <Formik
      enableReinitialize
      initialValues={initialValues}
      onSubmit={(response, actions) => {
        onSubmit(response);
        actions.setSubmitting(false);
        actions.resetForm();
        if (formCacheName) {
          localStorage.removeItem(formCacheName);
        }
      }}
    >
      {({ submitForm, isSubmitting, isValid, setFieldValue, values }) => {
        const enabled = !isSubmitting && isValid;
        return (
          <ObjectForm
            formCacheName={formCacheName}
            submitForm={submitForm}
            enabled={!isSubmitting && isValid}
            onCancel={onCancel}
            onDestroy={onDestroy}
            isDestroying={isDestroying}
            saveButtonLabel={saveButtonLabel}
            name="this response"
            isLoading={isLoading}
            spacing={0.75}
            noSubmit={extra.isCreating}
            customButtons={
              extra.isCreating && (
                <>
                  {extra.types.map((name) => (
                    <Grid size="grow" key={name} sx={{ color: "white" }}>
                      <Button
                        loading={isLoading}
                        onClick={() => {
                          setFieldValue("response_type", name);
                          submitForm();
                        }}
                        disabled={!enabled}
                        variant="contained"
                        color="inherit"
                        sx={{
                          width: "100%",
                          backgroundColor: (theme) => theme.palette.grey[800],
                          "&:hover": {
                            backgroundColor: (theme) => theme.palette.grey[700],
                          },
                        }}
                      >
                        <HelpStatusIcon status={name} />
                        <span style={{ paddingLeft: "5px" }}>{name}</span>
                      </Button>
                    </Grid>
                  ))}
                </>
              )
            }
          >
            {isChecker &&
              (extra.isCreating ||
                (extra.userClearance && extra.userClearance > Clearance.Hanich)) && (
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

            <Grid
              size={12}
              sx={{
                maxHeight: "25vh",
                overflowY: "auto",
                pt: 1,
                mt: -1,
              }}
            >
              <AutocompleteSyntaxHighlightedField
                language="markdown"
                name="contents"
                type="text"
                label="Comment"
                multiline
                minRows={2}
                fullWidth
                value={values.contents ?? undefined}
                options={topResponses}
                setValue={(value) => setFieldValue("contents", value)}
              />
            </Grid>
            {isChecker && extra.isCreating && extra.aiDraftEligible && extra.parentId && (
              <Grid size="grow">
                <DraftHelpReplyButton
                  contents={values.contents ?? ""}
                  helpId={extra.parentId}
                  setContents={(value) => setFieldValue("contents", value)}
                />
              </Grid>
            )}
            <Grid size="grow">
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
            {isCheckerResponse && (
              <>
                <Grid>
                  <Button color="inherit" onClick={handleExpandClick}>
                    More
                    <ExpandIcon expanded={expanded} />
                  </Button>
                </Grid>
                <Collapse
                  in={expanded}
                  timeout="auto"
                  sx={{ width: "100%", "&&": { mb: -1 } }}
                >
                  <Grid container spacing={1}>
                    <Grid size={6}>
                      <Field
                        component={CheckboxWithLabel}
                        name="segel_only"
                        type="checkbox"
                        Label={{
                          label: (
                            <Typography sx={{ fontSize: "0.8em" }}>
                              Hide from students
                            </Typography>
                          ),
                        }}
                      />
                    </Grid>
                    <Grid size={6}>
                      <Field
                        component={CheckboxWithLabel}
                        name="hide_checker_name"
                        type="checkbox"
                        Label={{
                          label: (
                            <Typography sx={{ fontSize: "0.8em" }}>
                              Hide checker name
                            </Typography>
                          ),
                        }}
                      />
                    </Grid>
                  </Grid>
                  {extra.isCreating && extra.extraTypes && (
                    <Grid container spacing={1} size={12}>
                      {extra.extraTypes.map((name) => (
                        <Grid size="grow" key={name} sx={{ color: "white" }}>
                          <Button
                            loading={isLoading}
                            onClick={() => {
                              setFieldValue("response_type", name);
                              submitForm();
                            }}
                            disabled={!enabled}
                            variant="contained"
                            color="inherit"
                            sx={{
                              width: "100%",
                              backgroundColor: (theme) => theme.palette.grey[800],
                              "&:hover": {
                                backgroundColor: (theme) => theme.palette.grey[700],
                              },
                            }}
                          >
                            <HelpStatusIcon status={name} />
                            <span style={{ paddingLeft: "5px" }}>{name}</span>
                          </Button>
                        </Grid>
                      ))}
                    </Grid>
                  )}
                </Collapse>
                <Grid size={12} sx={{ "&&": { mt: -1 } }}>
                  {!values.hide_checker_name && (
                    <Collapse
                      in={!expanded}
                      timeout="auto"
                      sx={{ pl: "6px", width: "100%" }}
                      onClick={() => {
                        if (!expanded) {
                          setExpanded(true);
                        }
                      }}
                    >
                      <Typography variant="caption" sx={{ fontStyle: "italic" }}>
                        Note: Your name will be visible to students!
                      </Typography>
                    </Collapse>
                  )}
                </Grid>
              </>
            )}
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
                  {helpRespondTypeNames.map((type) => (
                    <MenuItem key={type} value={type}>
                      <TitleStack>
                        <Box sx={{ display: "inline-flex", pr: 0.5 }}>
                          <HelpStatusIcon status={type as HelpResponseTypeEnum} />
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
