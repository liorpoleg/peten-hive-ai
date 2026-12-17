import ReviewsIcon from "@mui/icons-material/Reviews";
import Box from "@mui/material/Box";
import Breadcrumbs from "@mui/material/Breadcrumbs";
import Button from "@mui/material/Button";
import Checkbox from "@mui/material/Checkbox";
import FormControlLabel from "@mui/material/FormControlLabel";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useNavigate } from "@tanstack/react-router";
import { type ReactNode, useState } from "react";

import { useScheduleDailyReviewCreate } from "src/backend/api/core";
import { ClosableDialog } from "src/components/ClosableDialog";
import { HelpDialog } from "src/components/HelpDialog";
import { MessagePrompt } from "src/components/MessagePrompt";

const DailyReviewLink = ({ children }: { children: ReactNode }) => (
  <Breadcrumbs>
    <Typography variant="h6" color="secondary">
      {import.meta.env.HIVE_DAILY_REVIEW_SUBJECT_NAME}
    </Typography>
    <Typography variant="h6" color="secondary">
      {import.meta.env.HIVE_DAILY_REVIEW_MODULE_ORDER} -{" "}
      {import.meta.env.HIVE_DAILY_REVIEW_MODULE_NAME}
    </Typography>
    <Typography variant="h6" color="secondary">
      {children}
    </Typography>
  </Breadcrumbs>
);

const DailyReviewTemplateLink = () => (
  <DailyReviewLink>
    {import.meta.env.HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_ORDER} -{" "}
    {import.meta.env.HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_NAME}
  </DailyReviewLink>
);

const DailyReviewBaseLink = () => (
  <DailyReviewLink>
    {import.meta.env.HIVE_DAILY_REVIEW_BASE_EXERCISE_ORDER} -{" "}
    {import.meta.env.HIVE_DAILY_REVIEW_BASE_EXERCISE_NAME}
  </DailyReviewLink>
);

const DailyReviewHelp = () => (
  <>
    <Typography>
      The daily review is generated based on two exercises, the names can be
      configured in .env. <b>Make sure that they exist!</b>
    </Typography>
    <DailyReviewTemplateLink />
    <Typography>
      For each event, matching fields will be added to the review.
    </Typography>
    <Typography>
      For example, to create two fields for an event category, create fields with the
      same name as the category under this exercise, and set their description to the
      desired text. For each event with that category, these fields will be added to
      the review, with their name changed to the event name.
    </Typography>
    <Typography>
      Make sure to use the exact same name as the event category.
    </Typography>
    <DailyReviewBaseLink />
    <Typography>
      These fields will be added as-is to the end of every review.
    </Typography>
    <Typography variant="h6" color="secondary">
      Made a mistake?
    </Typography>
    <Typography sx={{ fontStyle: "italic" }}>
      No worries, delete the generated review exercise, make the desired changes, and
      generate again!
    </Typography>
  </>
);

export const DailyReview = ({ date }: { date: string }) => {
  const mutation = useScheduleDailyReviewCreate();
  const [loading, setLoading] = useState(false);
  const [showLessonNames, setShowLessonNames] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const [message, setMessage] = useState("");
  const navigate = useNavigate();
  return (
    <>
      <Tooltip title="Generate Daily Review">
        <IconButton
          onClick={() => {
            setIsOpen(true);
          }}
          color="primary"
        >
          <ReviewsIcon />
        </IconButton>
      </Tooltip>
      <ClosableDialog
        name="Generate Daily Review"
        extraButtons={
          <Box>
            <HelpDialog title="Generate Daily Review">
              <DailyReviewHelp />
            </HelpDialog>
          </Box>
        }
        open={isOpen}
        onClose={() => {
          setIsOpen(false);
        }}
      >
        <Grid container spacing={2}>
          <Grid size={12}>
            <Typography>
              A review will be created for each class marked as &quot;Daily
              Review&quot; in the class edit page.
            </Typography>
          </Grid>
          <Grid size={12}>
            <FormControlLabel
              control={
                <Checkbox
                  checked={showLessonNames}
                  onChange={(e) => {
                    setShowLessonNames(e.target.checked);
                  }}
                />
              }
              label="Show lesson names"
            />
          </Grid>
          <Grid size="grow">
            <Button
              loading={loading}
              variant="contained"
              onClick={() => {
                setLoading(true);
                mutation.mutate(
                  {
                    data: {
                      date,
                      show_lesson_names: showLessonNames,
                    },
                  },
                  {
                    onSuccess: (m) => {
                      setLoading(false);
                      setIsOpen(false);
                      navigate({
                        to: "/course/$subject/$module",
                        params: {
                          subject: m.parent_subject,
                          module: m.id,
                        },
                      });
                    },
                    onError: (e) => {
                      setLoading(false);
                      setMessage(e.errors[0].detail);
                    },
                  },
                );
              }}
              sx={{ width: "100%" }}
            >
              Generate
            </Button>
          </Grid>
          <Grid size="grow">
            <Button
              variant="outlined"
              onClick={() => {
                setIsOpen(false);
              }}
              sx={{ width: "100%" }}
            >
              Cancel
            </Button>
          </Grid>
        </Grid>
        <MessagePrompt
          message={message}
          onClose={() => {
            setMessage("");
          }}
          severity="error"
        />
      </ClosableDialog>
    </>
  );
};
