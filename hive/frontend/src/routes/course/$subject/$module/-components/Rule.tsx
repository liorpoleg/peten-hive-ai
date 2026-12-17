import AssignmentReturnIcon from "@mui/icons-material/AssignmentReturn";
import Groups2Icon from "@mui/icons-material/Groups2";
import ViewColumnIcon from "@mui/icons-material/ViewColumn";
import Box from "@mui/material/Box";
import Card from "@mui/material/Card";
import CardContent from "@mui/material/CardContent";
import CardHeader from "@mui/material/CardHeader";
import Chip from "@mui/material/Chip";
import { grey } from "@mui/material/colors";
import Grid from "@mui/material/Grid";
import Paper from "@mui/material/Paper";
import { getLuminance } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { ReactNode } from "react";

import { ObjectButton } from "src/backend/components/ObjectButton";
import { LessonRuleCreate, LessonRuleEdit } from "src/backend/forms/LessonRule";
import { QueueTitle } from "src/routes/course/-components/queues/QueueTitles";
import { ClassTitle } from "src/routes/mentor/-components/ClassTitle";

import { HierarchicalRule } from "./Rules";

const RuleSection = ({
  icon,
  iconColor,
  children,
  title,
  none,
}: {
  icon: ReactNode;
  iconColor?: string | null;
  children?: ReactNode;
  title: string;
  none: string;
}) => (
  <Tooltip title={title}>
    <Grid size="grow">
      <Paper
        sx={{
          p: 0,
          height: "100%",
          opacity: children ? 1 : 0.5,
          overflow: "hidden",
        }}
      >
        <Grid container sx={{ height: "100%" }}>
          <Grid>
            <Box
              sx={{
                height: "100%",
                display: "flex",
                alignItems: "center",
                p: 0.5,
                bgcolor: iconColor ?? ((theme) => theme.palette.background.paper),
                color: iconColor
                  ? getLuminance(iconColor) > 0.5
                    ? "black"
                    : "white"
                  : grey[500],
              }}
            >
              {icon}
            </Box>
          </Grid>
          <Grid
            size="grow"
            sx={{
              p: 1,
              display: "flex",
              flexDirection: "column",
              height: "100%",
              justifyContent: "center",
            }}
          >
            {children ?? (
              <Typography sx={{ fontStyle: "italic", color: grey[500] }}>
                {none}
              </Typography>
            )}
          </Grid>
        </Grid>
      </Paper>
    </Grid>
  </Tooltip>
);

export const Rule = ({
  rule,
  lesson,
  depth = 0,
  flexDirection,
}: {
  rule: HierarchicalRule;
  depth?: number;
  lesson: number;
  flexDirection: string;
}) => (
  <Card elevation={(depth + 2) * 2} sx={{ p: 0, mb: 1, ml: depth * 2 }}>
    <CardHeader
      title={
        <Grid container spacing={2}>
          <RuleSection
            icon={<Groups2Icon />}
            title={`Students this rule applies to${depth > 0 ? " (intersected with parent student groups)" : ""}`}
            none="All students"
          >
            {rule.student_groups_data && rule.student_groups_data.length > 0
              ? rule.student_groups_data.map((classroom) => (
                  <Box key={classroom.id} sx={{ width: "100%" }}>
                    <Chip
                      sx={{ height: "auto", my: 0.5, overflow: "hidden" }}
                      label={<ClassTitle link classroom={classroom} />}
                    />
                  </Box>
                ))
              : undefined}
          </RuleSection>
          <Grid>
            <Box
              sx={{
                height: "100%",
                display: "flex",
                alignItems: "center",
                color: (theme) => theme.palette.background.paper,
                transform: "scaleX(-1)",
              }}
            >
              <AssignmentReturnIcon />
            </Box>
          </Grid>
          <RuleSection
            icon={<ViewColumnIcon />}
            title="Queue this rule assigns"
            iconColor={rule.queue_data?.subject_color}
            none="No Queue"
          >
            {rule.queue_data ? <QueueTitle queue={rule.queue_data} /> : undefined}
          </RuleSection>
        </Grid>
      }
      action={
        <Box
          sx={{
            p: 1,
            display: "flex",
            flexDirection,
          }}
        >
          <ObjectButton edit icon name="Rule">
            {(closeCallback) => (
              <LessonRuleEdit
                parentId={lesson}
                id={rule.id}
                onDestroy={closeCallback}
                onCancel={closeCallback}
                onUpdate={closeCallback}
              />
            )}
          </ObjectButton>
          <ObjectButton edit={false} icon name="Nested Rule">
            {(closeCallback) => (
              <LessonRuleCreate
                lessonId={lesson}
                parentRuleId={rule.id}
                onCancel={closeCallback}
                onCreate={closeCallback}
              />
            )}
          </ObjectButton>
        </Box>
      }
      sx={{ p: 1 }}
    />
    {rule.children.length > 0 && (
      <CardContent sx={{ p: 1, "&.MuiCardContent-root:last-child": { pb: 1 } }}>
        {rule.children.map((child) => (
          <Rule
            lesson={lesson}
            key={child.id}
            rule={child}
            depth={depth + 1}
            flexDirection={flexDirection}
          />
        ))}
      </CardContent>
    )}
  </Card>
);
