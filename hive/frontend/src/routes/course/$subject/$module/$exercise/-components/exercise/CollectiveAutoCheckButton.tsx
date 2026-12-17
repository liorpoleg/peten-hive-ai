import AutoAwesomeIcon from "@mui/icons-material/AutoAwesome";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import SearchIcon from "@mui/icons-material/Search";
import Accordion from "@mui/material/Accordion";
import AccordionDetails from "@mui/material/AccordionDetails";
import AccordionSummary from "@mui/material/AccordionSummary";
import Alert from "@mui/material/Alert";
import AlertTitle from "@mui/material/AlertTitle";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Checkbox from "@mui/material/Checkbox";
import Chip from "@mui/material/Chip";
import Divider from "@mui/material/Divider";
import FormControlLabel from "@mui/material/FormControlLabel";
import InputAdornment from "@mui/material/InputAdornment";
import LinearProgress from "@mui/material/LinearProgress";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Slider from "@mui/material/Slider";
import Stack from "@mui/material/Stack";
import { alpha } from "@mui/material/styles";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import TextField from "@mui/material/TextField";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { useManagementUsersList } from "src/backend/api/core";
import { Assignment } from "src/backend/api/core.schemas";
import {
  CollectiveReviewPreview,
  CollectiveSubmissionGrade,
  useAIHelpCapabilities,
  useApplyCollectiveReview,
  useCollectiveReviewPreview,
} from "src/backend/api/hiveAI";
import { GenericError } from "src/backend/api/useFetcher";
import { ClosableDialog } from "src/components/ClosableDialog";

import {
  collectiveScoreChanged,
  collectiveSubmissionChanged,
  filterCollectiveResults,
} from "./collectiveReviewUi";

const errorMessage = (error: unknown) =>
  (error as GenericError | null)?.errors[0]?.detail ??
  "Collective grading could not be completed.";

const Score = ({
  value,
  proposed = false,
}: {
  value: number | string | null | undefined;
  proposed?: boolean;
}) => (
  <Chip
    color={proposed ? "secondary" : "default"}
    label={value ?? "—"}
    size="small"
    sx={{
      fontSize: proposed ? "0.9rem" : "0.8rem",
      fontWeight: proposed ? 700 : 500,
      minWidth: proposed ? 44 : 36,
    }}
    variant={proposed ? "filled" : "outlined"}
  />
);

const StudentReview = ({
  result,
  preview,
  studentName,
  expanded,
  onToggle,
  rubricFilter,
}: {
  result: CollectiveSubmissionGrade;
  preview: CollectiveReviewPreview;
  studentName: string;
  expanded: boolean;
  onToggle: () => void;
  rubricFilter: string;
}) => {
  const grades = result.rubrics.filter(
    (grade) => rubricFilter === "all" || String(grade.field_id) === rubricFilter,
  );
  const adjusted = result.rubrics.filter(collectiveScoreChanged).length;
  const modified = collectiveSubmissionChanged(result);

  return (
    <Accordion
      disableGutters
      expanded={expanded}
      onChange={onToggle}
      sx={{
        border: 1,
        borderColor: "divider",
        borderRadius: "8px !important",
        overflow: "hidden",
        "&::before": { display: "none" },
      }}
    >
      <AccordionSummary
        expandIcon={<ExpandMoreIcon />}
        sx={{
          bgcolor: expanded ? "action.selected" : "background.paper",
          minHeight: 58,
          "& .MuiAccordionSummary-content": { my: 1, minWidth: 0 },
        }}
      >
        <Stack
          alignItems={{ sm: "center" }}
          direction={{ xs: "column", sm: "row" }}
          gap={1}
          sx={{ minWidth: 0, width: "100%" }}
        >
          <Typography noWrap sx={{ flex: 1, fontWeight: 700 }}>
            {studentName}
          </Typography>
          <Stack direction="row" gap={1} useFlexGap flexWrap="wrap">
            <Chip
              label={`${grades.length} rubric${grades.length === 1 ? "" : "s"}`}
              size="small"
              variant="outlined"
            />
            <Tooltip
              title={
                modified
                  ? `${adjusted} proposed rubric score${adjusted === 1 ? "" : "s"} differ from the absolute score after cohort blending.`
                  : "All proposed rubric scores match their absolute scores."
              }
            >
              <Chip
                color={modified ? "secondary" : "default"}
                label={modified ? `Modified · ${adjusted}` : "Not modified"}
                size="small"
                variant={modified ? "filled" : "outlined"}
              />
            </Tooltip>
          </Stack>
        </Stack>
      </AccordionSummary>
      <AccordionDetails sx={{ p: 0 }}>
        <TableContainer>
          <Table aria-label={`${studentName} rubric proposals`} size="small">
            <TableHead>
              <TableRow>
                <TableCell sx={{ minWidth: 180 }}>Rubric</TableCell>
                <TableCell align="center">Absolute</TableCell>
                <TableCell align="center">Cohort</TableCell>
                <TableCell align="center">Proposed</TableCell>
                <TableCell sx={{ minWidth: 280 }}>Evidence</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {grades.map((grade) => {
                const rubric = preview.rubrics.find(
                  ({ field_id }) => field_id === grade.field_id,
                );
                const range =
                  rubric?.lower_limit != null && rubric.upper_limit != null
                    ? `${rubric.lower_limit}–${rubric.upper_limit}`
                    : null;
                return (
                  <TableRow key={`${result.assignment_id}-${grade.field_id}`}>
                    <TableCell>
                      <Typography sx={{ fontWeight: 600 }} variant="body2">
                        {rubric?.name ?? `Rubric #${grade.field_id}`}
                      </Typography>
                      {range && (
                        <Typography color="text.secondary" variant="caption">
                          Allowed range {range}
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell align="center">
                      <Score value={grade.absolute_score} />
                    </TableCell>
                    <TableCell align="center">
                      <Score value={grade.cohort_score} />
                    </TableCell>
                    <TableCell align="center">
                      <Score proposed value={grade.content} />
                    </TableCell>
                    <TableCell>
                      <Typography
                        color="text.secondary"
                        sx={{ lineHeight: 1.5, whiteSpace: "pre-wrap" }}
                        variant="body2"
                      >
                        {grade.explanation}
                      </Typography>
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </TableContainer>
      </AccordionDetails>
    </Accordion>
  );
};

const GradeReview = ({
  preview,
  studentNames,
  studentFilter,
  rubricFilter,
  expandedAssignments,
  onStudentFilterChange,
  onRubricFilterChange,
  onToggleAssignment,
  onExpandAll,
  onCollapseAll,
}: {
  preview: CollectiveReviewPreview;
  studentNames: Map<number, string>;
  studentFilter: string;
  rubricFilter: string;
  expandedAssignments: Set<number>;
  onStudentFilterChange: (value: string) => void;
  onRubricFilterChange: (value: string) => void;
  onToggleAssignment: (assignmentId: number) => void;
  onExpandAll: (assignmentIds: number[]) => void;
  onCollapseAll: () => void;
}) => {
  const results = filterCollectiveResults({
    results: preview.results,
    studentNames,
    studentFilter,
    rubricFilter,
  });

  return (
    <Stack spacing={1.5}>
      <Stack
        alignItems={{ sm: "center" }}
        direction={{ xs: "column", sm: "row" }}
        gap={1.5}
      >
        <TextField
          fullWidth
          label="Find a student"
          onChange={(event) => {
            onStudentFilterChange(event.target.value);
          }}
          size="small"
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon fontSize="small" />
                </InputAdornment>
              ),
            },
          }}
          value={studentFilter}
        />
        <TextField
          label="Rubric"
          onChange={(event) => {
            onRubricFilterChange(event.target.value);
          }}
          select
          size="small"
          sx={{ minWidth: 220 }}
          value={rubricFilter}
        >
          <MenuItem value="all">All rubrics</MenuItem>
          {preview.rubrics.map((rubric) => (
            <MenuItem key={rubric.field_id} value={String(rubric.field_id)}>
              {rubric.name}
            </MenuItem>
          ))}
        </TextField>
      </Stack>
      <Stack alignItems="center" direction="row" justifyContent="space-between">
        <Typography color="text.secondary" variant="body2">
          Showing {results.length} of {preview.results.length} students
        </Typography>
        <Stack direction="row" spacing={0.5}>
          <Button
            disabled={results.length === 0}
            onClick={() => {
              onExpandAll(results.map(({ assignment_id }) => assignment_id));
            }}
            size="small"
          >
            Expand all
          </Button>
          <Button onClick={onCollapseAll} size="small">
            Collapse all
          </Button>
        </Stack>
      </Stack>
      {results.length === 0 ? (
        <Alert severity="info">No students match these filters.</Alert>
      ) : (
        <Stack spacing={1}>
          {results.map((result) => (
            <StudentReview
              expanded={expandedAssignments.has(result.assignment_id)}
              key={result.assignment_id}
              onToggle={() => {
                onToggleAssignment(result.assignment_id);
              }}
              preview={preview}
              result={result}
              rubricFilter={rubricFilter}
              studentName={
                studentNames.get(result.hanich_id) ?? `Student #${result.hanich_id}`
              }
            />
          ))}
        </Stack>
      )}
    </Stack>
  );
};

export const CollectiveAutoCheckButton = ({
  exerciseId,
  assignments,
}: {
  exerciseId: number;
  assignments: Assignment[];
}) => {
  const aiEnabled = import.meta.env.HIVE_ENABLE_AI == "True";
  const capabilities = useAIHelpCapabilities(aiEnabled);
  const previewMutation = useCollectiveReviewPreview();
  const applyMutation = useApplyCollectiveReview();
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const [relativeWeight, setRelativeWeight] = useState(35);
  const [confirmed, setConfirmed] = useState(false);
  const [preview, setPreview] = useState<CollectiveReviewPreview>();
  const [studentFilter, setStudentFilter] = useState("");
  const [rubricFilter, setRubricFilter] = useState("all");
  const [expandedAssignments, setExpandedAssignments] = useState<Set<number>>(
    new Set(),
  );
  const users = useManagementUsersList(undefined, {
    query: { enabled: open, staleTime: 30_000 },
  });

  if (!aiEnabled || capabilities.data?.collective_autocheck?.enabled !== true) {
    return null;
  }

  const unavailable =
    capabilities.isError || !capabilities.data.collective_autocheck.available;
  const buttonTooltip =
    assignments.length < 2
      ? "At least two assigned students are needed for a cohort review."
      : unavailable
        ? (capabilities.data.collective_autocheck.reason ??
          "Collective AI review is unavailable in AI settings.")
        : "Compare all latest submissions against the same rubric";
  const studentNames = new Map(
    (users.data ?? []).map((student) => [student.id, student.display_name]),
  );
  const close = () => {
    if (previewMutation.isPending || applyMutation.isPending) return;
    setOpen(false);
  };
  const resetPreview = () => {
    setPreview(undefined);
    setConfirmed(false);
    setStudentFilter("");
    setRubricFilter("all");
    setExpandedAssignments(new Set());
    previewMutation.reset();
    applyMutation.reset();
  };
  const toggleAssignment = (assignmentId: number) => {
    setExpandedAssignments((current) => {
      const next = new Set(current);
      if (next.has(assignmentId)) next.delete(assignmentId);
      else next.add(assignmentId);
      return next;
    });
  };
  const totalGrades = preview?.results.reduce(
    (total, result) => total + result.rubrics.length,
    0,
  );

  return (
    <>
      <Tooltip title={buttonTooltip}>
        <span>
          <Button
            color="secondary"
            disabled={
              unavailable || capabilities.isLoading || assignments.length < 2
            }
            onClick={() => {
              setOpen(true);
            }}
            startIcon={<AutoAwesomeIcon />}
            variant="outlined"
          >
            Bulk AI rubric review
          </Button>
        </span>
      </Tooltip>
      <ClosableDialog
        name={
          <Box>
            <Typography component="span" sx={{ fontWeight: 700 }} variant="h6">
              Review cohort with AI
            </Typography>
            <Typography
              color="text.secondary"
              sx={{ lineHeight: 1.3 }}
              variant="body2"
            >
              Compare proposals, inspect evidence, then decide what to post.
            </Typography>
          </Box>
        }
        open={open}
        onClose={close}
        minHeight={82}
        minWidth={90}
        dialogActions={
          <>
            <Button
              disabled={previewMutation.isPending || applyMutation.isPending}
              onClick={close}
            >
              Close
            </Button>
            {!preview && (
              <Button
                loading={previewMutation.isPending}
                onClick={() => {
                  previewMutation.mutate(
                    { exerciseId, relativeWeight },
                    {
                      onSuccess: (result) => {
                        setPreview(result);
                        setConfirmed(false);
                        setExpandedAssignments(
                          new Set(
                            result.results
                              .slice(0, 1)
                              .map(({ assignment_id }) => assignment_id),
                          ),
                        );
                      },
                    },
                  );
                }}
                startIcon={<AutoAwesomeIcon />}
                variant="contained"
              >
                Generate preview
              </Button>
            )}
            {preview && !preview.applied && (
              <Button
                color="secondary"
                disabled={!confirmed}
                loading={applyMutation.isPending}
                onClick={() => {
                  applyMutation.mutate(preview.preview_id, {
                    onSuccess: (result) => {
                      setPreview({ ...preview, applied: result.applied });
                      queryClient.invalidateQueries({
                        queryKey: ["api", "core", "assignments"],
                      });
                    },
                  });
                }}
                variant="contained"
              >
                Post {preview.results.length} staff-only reviews
              </Button>
            )}
            {preview?.applied && (
              <Button onClick={resetPreview} variant="outlined">
                Start another review
              </Button>
            )}
          </>
        }
      >
        <Stack spacing={2.5}>
          <Alert severity="warning">
            <AlertTitle>Human review is required</AlertTitle>
            AI proposes staff-only rubric values; it does not objectively measure
            students or change assignment status. Nothing is posted until you review
            the evidence and confirm the final step.
          </Alert>
          {!preview && (
            <>
              <Box>
                <Typography color="secondary" variant="overline">
                  Step 1 of 2 · Calibrate
                </Typography>
                <Typography sx={{ fontWeight: 700 }} variant="h6">
                  Choose how the cohort should influence scores
                </Typography>
                <Typography color="text.secondary" variant="body2">
                  The model creates absolute and cohort-relative scores separately.
                  Hive blends them deterministically using this setting.
                </Typography>
              </Box>
              <Paper
                sx={{
                  background: (theme) =>
                    `linear-gradient(135deg, ${alpha(theme.palette.secondary.main, 0.1)}, ${alpha(theme.palette.background.paper, 0.96)} 48%)`,
                  borderColor: (theme) => alpha(theme.palette.secondary.main, 0.35),
                  borderRadius: 2.5,
                  p: { xs: 2, sm: 3 },
                }}
                variant="outlined"
              >
                <Stack spacing={2.5}>
                  <Stack
                    direction={{ xs: "column", sm: "row" }}
                    justifyContent="space-between"
                    spacing={1}
                  >
                    <Box>
                      <Typography sx={{ fontWeight: 700 }}>
                        Cohort influence
                      </Typography>
                      <Typography color="text.secondary" variant="body2">
                        Recommended starting point: 35%
                      </Typography>
                    </Box>
                    <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
                      <Chip
                        label={`${100 - relativeWeight}% absolute`}
                        size="small"
                        variant="outlined"
                      />
                      <Chip
                        color="secondary"
                        label={`${relativeWeight}% cohort`}
                        size="small"
                      />
                    </Stack>
                  </Stack>
                  <Box sx={{ px: { xs: 0.5, sm: 1.5 }, pt: 1.5 }}>
                    <Slider
                      aria-label="Cohort influence"
                      disabled={previewMutation.isPending}
                      marks={[{ value: 0 }, { value: 35 }, { value: 100 }]}
                      onChange={(_, value) => {
                        setRelativeWeight(value);
                      }}
                      step={5}
                      sx={{
                        height: 8,
                        mb: 0.5,
                        "& .MuiSlider-mark": {
                          borderRadius: 1,
                          height: 8,
                          width: 2,
                        },
                        "& .MuiSlider-rail": { opacity: 0.2 },
                        "& .MuiSlider-thumb": {
                          bgcolor: "background.paper",
                          border: "3px solid currentColor",
                          boxShadow: 2,
                          height: 24,
                          width: 24,
                          "&::before": { boxShadow: "none" },
                        },
                        "& .MuiSlider-track": { border: 0 },
                      }}
                      value={relativeWeight}
                      valueLabelDisplay="on"
                      valueLabelFormat={(value) => `${value}%`}
                    />
                    <Box
                      sx={{
                        display: "grid",
                        gridTemplateColumns: "1fr 1fr 1fr",
                        mt: 0.5,
                      }}
                    >
                      <Typography
                        color="text.secondary"
                        sx={{ fontWeight: 600, justifySelf: "start" }}
                        variant="caption"
                      >
                        Absolute only
                      </Typography>
                      <Typography
                        color="text.secondary"
                        sx={{ fontWeight: 600, justifySelf: "center" }}
                        variant="caption"
                      >
                        Balanced
                      </Typography>
                      <Typography
                        color="text.secondary"
                        sx={{ fontWeight: 600, justifySelf: "end" }}
                        variant="caption"
                      >
                        Cohort only
                      </Typography>
                    </Box>
                    <Box
                      aria-hidden="true"
                      sx={{
                        bgcolor: "action.selected",
                        borderRadius: 999,
                        display: "flex",
                        height: 6,
                        mt: 1.5,
                        overflow: "hidden",
                      }}
                    >
                      <Box
                        sx={{
                          bgcolor: "text.secondary",
                          opacity: 0.45,
                          width: `${100 - relativeWeight}%`,
                        }}
                      />
                      <Box
                        sx={{
                          bgcolor: "secondary.main",
                          width: `${relativeWeight}%`,
                        }}
                      />
                    </Box>
                  </Box>
                  <Divider />
                  <Stack
                    direction={{ xs: "column", sm: "row" }}
                    divider={<Divider flexItem orientation="vertical" />}
                    spacing={2}
                  >
                    <Box sx={{ flex: 1 }}>
                      <Typography sx={{ fontWeight: 700 }}>
                        {assignments.length} students assigned
                      </Typography>
                      <Typography color="text.secondary" variant="body2">
                        The latest submitted response for each student is considered.
                      </Typography>
                    </Box>
                    <Box sx={{ flex: 1 }}>
                      <Typography sx={{ fontWeight: 700 }}>Preview first</Typography>
                      <Typography color="text.secondary" variant="body2">
                        You can inspect every score and explanation before posting.
                      </Typography>
                    </Box>
                    <Box sx={{ flex: 1 }}>
                      <Typography sx={{ fontWeight: 700 }}>
                        No forced curve
                      </Typography>
                      <Typography color="text.secondary" variant="body2">
                        Ties are allowed and no quota of high or low grades is
                        imposed.
                      </Typography>
                    </Box>
                  </Stack>
                </Stack>
              </Paper>
            </>
          )}
          {previewMutation.isPending && (
            <Paper aria-live="polite" sx={{ overflow: "hidden" }} variant="outlined">
              <LinearProgress color="secondary" />
              <Box sx={{ p: 2 }}>
                <Typography sx={{ fontWeight: 700 }}>
                  Comparing the cohort…
                </Typography>
                <Typography color="text.secondary" variant="body2">
                  Reading the latest submissions and preparing rubric evidence can
                  take several minutes. Keep this dialog open.
                </Typography>
              </Box>
            </Paper>
          )}
          {previewMutation.error && (
            <Alert severity="error">
              <AlertTitle>Preview could not be generated</AlertTitle>
              {errorMessage(previewMutation.error)} Review the AI settings or try
              again.
            </Alert>
          )}
          {applyMutation.error && (
            <Alert severity="error">
              <AlertTitle>Reviews were not fully posted</AlertTitle>
              {errorMessage(applyMutation.error)} It is safe to retry; completed
              posts are tracked and will not be duplicated.
            </Alert>
          )}
          {preview && preview.warnings.length > 0 && (
            <Alert severity="warning">
              <AlertTitle>
                {preview.warnings.length} item
                {preview.warnings.length === 1 ? "" : "s"} need attention
              </AlertTitle>
              <Box component="ul" sx={{ mb: 0, mt: 0.5, pl: 2.5 }}>
                {preview.warnings.map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
              </Box>
            </Alert>
          )}
          {preview && (
            <>
              <Alert severity={preview.applied ? "success" : "info"}>
                <AlertTitle>
                  {preview.applied ? "Reviews posted" : "Preview ready"}
                </AlertTitle>
                {preview.applied
                  ? `${preview.results.length} staff-only reviews were posted. Assignment statuses were not changed.`
                  : "Open each student to inspect the proposed values and supporting evidence before posting."}
              </Alert>
              <Box>
                <Typography color="secondary" variant="overline">
                  Step 2 of 2 · Review
                </Typography>
                <Stack direction="row" flexWrap="wrap" gap={1} useFlexGap>
                  <Chip label={`${preview.results.length} students`} />
                  <Chip label={`${preview.rubrics.length} rubrics`} />
                  <Chip label={`${totalGrades ?? 0} proposed values`} />
                  <Chip label={`${preview.relative_weight}% cohort influence`} />
                  <Chip label={preview.model} variant="outlined" />
                  <Chip
                    label={preview.egress_class.split("_").join(" ")}
                    variant="outlined"
                  />
                  {preview.reused_generation && (
                    <Chip color="success" label="Reweighted without a model call" />
                  )}
                  {preview.cached && !preview.reused_generation && (
                    <Chip color="success" label="Cached preview" />
                  )}
                  {(preview.input_tokens != null ||
                    preview.output_tokens != null) && (
                    <Chip
                      label={`${preview.input_tokens ?? "?"} in · ${preview.output_tokens ?? "?"} out tokens`}
                      variant="outlined"
                    />
                  )}
                </Stack>
              </Box>
              <GradeReview
                expandedAssignments={expandedAssignments}
                onCollapseAll={() => {
                  setExpandedAssignments(new Set());
                }}
                onExpandAll={(assignmentIds) => {
                  setExpandedAssignments(new Set(assignmentIds));
                }}
                onRubricFilterChange={setRubricFilter}
                onStudentFilterChange={setStudentFilter}
                onToggleAssignment={toggleAssignment}
                preview={preview}
                rubricFilter={rubricFilter}
                studentFilter={studentFilter}
                studentNames={studentNames}
              />
              {!preview.applied && (
                <Paper sx={{ p: 2 }} variant="outlined">
                  <Typography sx={{ fontWeight: 700 }}>Ready to post?</Typography>
                  <Typography color="text.secondary" variant="body2">
                    This creates staff-only rubric comments for{" "}
                    {preview.results.length} submissions. It does not notify students
                    or change assignment status.
                  </Typography>
                  <FormControlLabel
                    control={
                      <Checkbox
                        checked={confirmed}
                        onChange={(event) => {
                          setConfirmed(event.target.checked);
                        }}
                      />
                    }
                    label="I reviewed the proposals and understand how cohort influence can affect fairness."
                    sx={{ alignItems: "flex-start", mt: 1 }}
                  />
                </Paper>
              )}
              {!preview.applied && (
                <Button
                  onClick={resetPreview}
                  size="small"
                  sx={{ alignSelf: "start" }}
                >
                  Adjust weight or refresh submissions
                </Button>
              )}
            </>
          )}
        </Stack>
      </ClosableDialog>
    </>
  );
};
