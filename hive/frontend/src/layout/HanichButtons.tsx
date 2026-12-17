import HomeRepairServiceIcon from "@mui/icons-material/HomeRepairService";
import PanToolIcon from "@mui/icons-material/PanTool";
import Wc from "@mui/icons-material/Wc";
import Box from "@mui/material/Box";
import Breadcrumbs from "@mui/material/Breadcrumbs";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import IconButton from "@mui/material/IconButton";
import { darken } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { useManagementUsersMePartialUpdate } from "src/backend/api/core";
import { StatusEnum } from "src/backend/api/core.schemas";
import { ClosableDialog } from "src/components/ClosableDialog";
import { AssignmentStatusIcon } from "src/routes/course/-components/assignments/AssignmentStatusIcon";
import { useAllUserData } from "src/routes/login/-components/hooks";

import { CheckIn } from "./CheckIn";
import { messageWorker } from "./notifications/messageWorker";

const Waiting = () => (
  <Box
    position="absolute"
    width="100%"
    height="100%"
    display="flex"
    alignItems="center"
    justifyContent="center"
  >
    <CircularProgress sx={{ color: (theme) => theme.palette.secondary.main }} />
  </Box>
);

export const HanichButtons = () => {
  const currentUser = useAllUserData();

  const [select, setSelect] = useState(false);
  const [loading, setLoading] = useState(false);

  const isWaitingForToilet = currentUser.status == StatusEnum.Toilet_Request;
  const isHandRaised = currentUser.status == StatusEnum.Raised_Hand;

  const mutation = useManagementUsersMePartialUpdate();

  const queryClient = useQueryClient();

  const update = () => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "management", "users", "me"],
    });
  };

  const navigate = useNavigate();

  const setStatus = (status: StatusEnum) => {
    mutation.mutate({ data: { status } }, { onSuccess: update });
  };

  useEffect(() => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "course", "exercises"],
    });
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "course", "modules"],
    });
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "course", "subjects"],
    });
    queryClient.invalidateQueries({ queryKey: ["api", "core", "assignments"] });
    queryClient.invalidateQueries({ queryKey: ["api", "core", "help"] });
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "management", "users", "me"],
    });
  }, [queryClient, currentUser.current_assignment]);

  useEffect(() => {
    messageWorker({
      type: "student/current-assignment",
      assignment: currentUser.current_assignment ?? null,
      body: currentUser.current_assignment__exercise_name,
      path: `course/${currentUser.current_assignment__subject_id}/${currentUser.current_assignment__module_id}/${currentUser.current_assignment__exercise_id}/`,
    });
  }, [
    currentUser.current_assignment,
    currentUser.current_assignment__exercise_id,
    currentUser.current_assignment__exercise_name,
    currentUser.current_assignment__module_id,
    currentUser.current_assignment__subject_id,
  ]);

  return (
    <>
      <CheckIn />

      <ClosableDialog
        name="Current Exercise Changed!"
        open={!currentUser.confirmed && !!currentUser.current_assignment}
        onClose={() => undefined}
        withCloseIcon={false}
      >
        <Box>
          Your current exercise has changed to{" "}
          {currentUser.current_assignment__exercise_name}.
        </Box>
        <Box>Please confirm you are starting to work on it!</Box>
        <Button
          color="secondary"
          variant="contained"
          sx={{ width: "38%", mr: "2%", mt: 2 }}
          onClick={() => {
            mutation.mutate({ data: { confirmed: true } }, { onSuccess: update });
          }}
        >
          Confirm
        </Button>
        <Button
          onClick={() => {
            mutation.mutate(
              {
                data: {
                  confirmed: true,
                },
              },
              {
                onSuccess: () => {
                  update();
                  navigate({
                    to: "/course/$subject/$module/$exercise",
                    params: {
                      subject: currentUser.current_assignment__subject_id,
                      module: currentUser.current_assignment__module_id,
                      exercise: currentUser.current_assignment__exercise_id,
                    },
                  });
                },
              },
            );
          }}
          variant="contained"
          sx={{ width: "60%", mt: 2 }}
        >
          Confirm & Go To Exercise
        </Button>
      </ClosableDialog>

      <ClosableDialog
        name="Select Exercise"
        open={
          select ||
          (!currentUser.confirmed &&
            currentUser.current_assignment_options.length > 1)
        }
        onClose={() => undefined}
        withCloseIcon={false}
      >
        <Typography>
          Please choose which exercise you&apos;d like to work on.
        </Typography>
        <Box>
          You can always change your choice by clicking on the{" "}
          <Typography
            sx={{ display: "inline-block", pr: 1, verticalAlign: "middle" }}
          >
            <HomeRepairServiceIcon />
          </Typography>
          button!
        </Box>
        {currentUser.current_assignment_options.map((assignment) => (
          <Button
            loading={loading}
            key={assignment.id}
            onClick={() => {
              setLoading(true);
              mutation.mutate(
                {
                  data: {
                    confirmed: true,
                    current_assignment: assignment.id,
                  },
                },
                {
                  onSuccess: () => {
                    update();
                    navigate({
                      to: "/course/$subject/$module/$exercise",
                      params: {
                        subject: assignment.parent_subject,
                        module: assignment.parent_module,
                        exercise: assignment.exercise,
                      },
                    });
                    setSelect(false);
                    setTimeout(() => {
                      setLoading(false);
                    }, 1000);
                  },
                },
              );
            }}
            variant="contained"
            sx={{
              m: 1,
              bgcolor: assignment.parent_subject_color,
              "&:hover": {
                bgcolor: darken(assignment.parent_subject_color, 0.2),
              },
            }}
            color="inherit"
            loadingPosition="start"
            startIcon={
              <AssignmentStatusIcon status={assignment.assignment_status} />
            }
          >
            <Breadcrumbs sx={{ display: "inline" }}>
              <Typography>{assignment.parent_subject_symbol}</Typography>
              <Typography>{assignment.parent_module_name}</Typography>
              <Typography>{assignment.exercise_name}</Typography>
            </Breadcrumbs>
          </Button>
        ))}
      </ClosableDialog>

      <Tooltip
        title={
          currentUser.current_assignment_options.length > 1
            ? "Select exercise"
            : currentUser.current_assignment
              ? "Go to current exercise"
              : ""
        }
      >
        <span>
          <IconButton
            size="large"
            disabled={!currentUser.current_assignment}
            onClick={() => {
              if (currentUser.current_assignment_options.length > 1) {
                setSelect(true);
              } else {
                navigate({
                  to: "/course/$subject/$module/$exercise",
                  params: {
                    subject: currentUser.current_assignment__subject_id,
                    module: currentUser.current_assignment__module_id,
                    exercise: currentUser.current_assignment__exercise_id,
                  },
                });
              }
            }}
          >
            <HomeRepairServiceIcon />
          </IconButton>
        </span>
      </Tooltip>
      {currentUser.hanich_raise_hand && (
        <Tooltip
          title={
            isHandRaised
              ? "Your virtual hand is raised"
              : "Raise virtual hand to Segel"
          }
        >
          <Box sx={{ position: "relative" }}>
            {isHandRaised && <Waiting />}
            <IconButton
              size="large"
              color={isHandRaised ? "secondary" : "inherit"}
              onClick={() => {
                setStatus(
                  isHandRaised ? StatusEnum.Present : StatusEnum.Raised_Hand,
                );
              }}
            >
              <PanToolIcon sx={{ ml: "-2px" }} />
            </IconButton>
          </Box>
        </Tooltip>
      )}
      <Tooltip
        title={
          isWaitingForToilet ? "Waiting for permission..." : "Ask to take a break"
        }
      >
        <Box sx={{ position: "relative" }}>
          {isWaitingForToilet && <Waiting />}
          <IconButton
            size="large"
            color={isWaitingForToilet ? "secondary" : "inherit"}
            onClick={() => {
              setStatus(
                isWaitingForToilet ? StatusEnum.Present : StatusEnum.Toilet_Request,
              );
            }}
          >
            <Wc />
          </IconButton>
        </Box>
      </Tooltip>
    </>
  );
};
