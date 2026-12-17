import PauseCircleIcon from "@mui/icons-material/PauseCircle";
import Box from "@mui/material/Box";
import MuiButtonBase from "@mui/material/ButtonBase";
import Chip from "@mui/material/Chip";
import MuiLink from "@mui/material/Link";
import { useTheme, getLuminance, darken } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { createLink } from "@tanstack/react-router";
import { ComponentProps, forwardRef } from "react";

import { useTagsListSuspense } from "src/backend/api/core";
import { Exercise } from "src/backend/api/core.schemas";
import { ButtonBase } from "src/components/Links";

const sizedMath = (
  width: number,
  rows: number,
  length: number,
  maxFontSize: number,
) => Math.min((width * rows) / length, maxFontSize);

const SizedLinkInternal = (
  {
    name,
    color,
    size,
    ...props
  }: {
    name: string;
    color: string;
    size: number;
  } & ComponentProps<typeof MuiLink>,
  ref: React.ForwardedRef<HTMLAnchorElement>,
) => {
  const theme = useTheme();
  const fontSize = sizedMath(size, 2, name.length, 12);
  return (
    <Tooltip title={fontSize < 9 ? name : ""}>
      <MuiButtonBase
        component={MuiLink}
        ref={ref}
        sx={{
          fontSize,
          textAlign: "center",
          height: `${size / 5}px`,
          lineHeight: `${size / 5}px`,
          width: "100%",
          pb: 0.3,
          pt: 0.2,
          bgcolor: "rgba(0,0,0,0.5)",
          textDecoration: "none",
          "&:hover": {
            bgcolor: "rgba(0,0,0,0.8)",
          },
          transition: theme.transitions.create(["background-color"]),
          color,
          WebkitBoxOrient: "vertical",
          WebkitLineClamp: "2",
          overflow: "hidden",
          textOverflow: "ellipsis",
        }}
        {...props}
      >
        <Box>{name}</Box>
      </MuiButtonBase>
    </Tooltip>
  );
};

const SizedLink = createLink(forwardRef(SizedLinkInternal));

export const ExerciseTitle = ({
  exercise,
  hideSubject = false,
  hideModule = false,
  size = 100,
  disabled = false,
}: {
  exercise: Exercise;
  hideSubject?: boolean;
  hideModule?: boolean;
  size?: number;
  disabled?: boolean;
}) => {
  const { data: tags } = useTagsListSuspense();
  const theme = useTheme();
  const name = `${exercise.order} - ${exercise.name}`;
  const exerciseTitleSize = sizedMath(size, 4, name.length, size >= 100 ? 14 : 12);
  const tooltip = exercise.is_lecture ? "Lecture" : "";
  const color =
    getLuminance(exercise.parent_subject_color) > 0.5 ? "black" : "white";
  const subjectModuleColor =
    getLuminance(darken(exercise.parent_subject_color, 0.5)) > 0.5
      ? "black"
      : "white";
  return (
    <>
      {!hideSubject && (
        <SizedLink
          to="/course/$subject"
          params={{
            subject: exercise.parent_subject,
          }}
          name={`${exercise.parent_subject_symbol}. ${exercise.parent_subject_name}`}
          size={size}
          color={subjectModuleColor}
        />
      )}
      {!hideModule && (
        <SizedLink
          to="/course/$subject/$module"
          params={{
            subject: exercise.parent_subject,
            module: exercise.parent_module,
          }}
          name={`${exercise.parent_module_order} - ${exercise.parent_module_name}`}
          size={size}
          color={subjectModuleColor}
        />
      )}

      <Box
        sx={{
          height: size - (hideModule ? 0 : size / 5) - (hideSubject ? 0 : size / 5),
        }}
      >
        <Tooltip title={exerciseTitleSize < 9 ? `${tooltip}: ${name}` : tooltip}>
          <ButtonBase
            to="/course/$subject/$module/$exercise"
            params={{
              subject: exercise.parent_subject,
              module: exercise.parent_module,
              exercise: exercise.id,
            }}
            sx={{
              textDecoration: "none",
              "&:hover": {
                bgcolor: "rgba(0,0,0,0.3)",
              },
              transition: theme.transitions.create(["background-color"]),
              height: "100%",
              display: "flex",
              justifyContent: "center",
              flexDirection: "column",
              width: "100%",
              pt: exercise.tags.length > 0 ? 0 : -0.8,
            }}
          >
            <Typography
              color={theme.palette.grey[100]}
              sx={{
                fontSize: exerciseTitleSize,
                textAlign: "center",
                width: "100%",
                pb: 0.3,
                pt: 0.2,
                bgcolor: "initial",
                lineHeight: "1em",
                color,
                fontStyle: exercise.is_lecture ? "italic" : undefined,
                WebkitBoxOrient: "vertical",
                WebkitLineClamp: "2",
                overflow: "hidden",
                textOverflow: "ellipsis",
              }}
            >
              {name}
              {disabled && (
                <Tooltip title="This item is disabled, and will not be assigned to students">
                  <PauseCircleIcon sx={{ pb: "0.05em", verticalAlign: "middle" }} />
                </Tooltip>
              )}
            </Typography>

            <Box
              sx={{
                display: "inline",
                textAlign: "center",
                width: "100%",
              }}
            >
              {exercise.tags.map((t) => {
                const tag = tags.find((tag) => tag.name == t);
                if (!tag) return null;
                return (
                  <Tooltip key={tag.name} title={tag.name}>
                    <Chip
                      size="small"
                      label={tag.name.charAt(0)}
                      sx={{
                        background: tag.color,
                        border: "1px solid white",
                        height: "1.25rem",
                        width: "1.25rem",
                        fontSize: "0.75rem",
                        mx: "2px",
                        mt: -0.5,
                        ".MuiChip-label": {
                          p: 0,
                        },
                      }}
                    />
                  </Tooltip>
                );
              })}
            </Box>
          </ButtonBase>
        </Tooltip>
      </Box>
    </>
  );
};
