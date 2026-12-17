import CardActions from "@mui/material/CardActions";
import CardContent from "@mui/material/CardContent";
import CardHeader from "@mui/material/CardHeader";
import Grid from "@mui/material/Grid";
import List from "@mui/material/List";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";
import { useEffect, useState, useRef } from "react";

import {
  useHelpLockUpdate,
  useHelpUnlockUpdate,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import { Help as HelpType, HelpTypeEnum } from "src/backend/api/core.schemas";
import {
  ChatResponseEdit,
  ChatResponseCreate,
} from "src/backend/forms/ChatResponse";
import {
  HelpResponseEdit,
  HelpResponseCreate,
} from "src/backend/forms/HelpResponse";
import { Alert } from "src/components/Alert";
import { Boundary } from "src/components/Boundary";
import { Markdown } from "src/components/Markdown";
import { ThreadResponse } from "src/components/ThreadResponse";
import { useClearHelpNotifications } from "src/layout/notifications/useClearHelpNotifications";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { getTitle } from "src/utils/getTitle";
import { useToggleEditing } from "src/utils/useToggleEditing";

import { HanichHelpActions, HelpActions } from "./HelpActions";
import { HelpResponse } from "./HelpResponse";
import { HelpTitle } from "./HelpTitle";
import { useHideOnScroll } from "./HideOnScroll";

export const Help = ({
  help,
  singular = false,
}: {
  help: HelpType;
  singular?: boolean;
}) => {
  const { isChecker, isHanich, id } = useImmutableUserData();

  const lockMutation = useHelpLockUpdate();
  const unlockMutation = useHelpUnlockUpdate();

  const [height, setHeight] = useState(0);

  const editable = isHanich || help.checker == id;

  const { data: user } = useManagementUsersRetrieveSuspense(help.user);

  const { clearNotifications, filteredNotifications } = useClearHelpNotifications(
    help.id,
  );
  const sentinelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = sentinelRef.current;
    if (!el || filteredNotifications.length === 0) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting && document.visibilityState === "visible") {
          clearNotifications();
          observer.disconnect();
        }
      },
      { threshold: 1.0, rootMargin: "1px 0px 0px 0px" },
    );

    observer.observe(el);

    return () => {
      observer.disconnect();
    };
  }, [
    clearNotifications,
    help.id,
    filteredNotifications,
    filteredNotifications.length,
  ]);
  const toggleEditing = useToggleEditing(help, lockMutation, unlockMutation, [
    "api",
    "core",
    "help",
  ]);

  const [show, scrollableRef, headerRef] = useHideOnScroll<
    HTMLDivElement,
    HTMLDivElement
  >();

  useEffect(() => {
    if (headerRef.current) setHeight(headerRef.current.clientHeight);
  }, [headerRef, setHeight]);

  const updateScroll = () => {
    const obj = scrollableRef.current;
    if (!obj) return;
    setTimeout(() => (obj.scrollTop = obj.scrollHeight - obj.offsetHeight), 200);
  };

  const theme = useTheme();

  const [isHover, setIsHover] = useState(false);

  const isActive = singular || isHover;

  useEffect(() => {
    if (singular && user.display_name) {
      document.title =
        help.help_type === HelpTypeEnum.Chat
          ? getTitle(`Chat - ${user.display_name}`)
          : getTitle(`Help - ${user.display_name}`);
    }
  }, [singular, help.help_type, user.display_name]);

  return (
    <Grid
      container
      wrap="nowrap"
      flexDirection="column"
      ref={scrollableRef}
      onMouseEnter={() => {
        setIsHover(true);
      }}
      onMouseLeave={() => {
        setIsHover(false);
      }}
      sx={
        singular
          ? {}
          : {
              overflowY: "auto",
              overflowX: "hidden",
              height: "60vh",
              overscrollBehavior: "auto contain",
              scrollBehavior: "smooth",
            }
      }
    >
      <CardHeader
        title={<HelpTitle singular={singular} help={help} isActive={isActive} />}
        subheader={
          isChecker ? (
            <>
              <HelpActions help={help} isActive={isActive} />
              <Markdown>{user.checkers_brief ?? ""}</Markdown>
              <Boundary ui>
                <List
                  sx={{
                    maxHeight: "15vh",
                    overflow: "auto",
                    overscrollBehavior: "auto contain",
                  }}
                >
                  {help.notifications.map((n) => (
                    <Alert
                      notification={n}
                      key={n.id}
                      isActive={isActive}
                      queryKey={["api", "core", "help"]}
                    />
                  ))}
                </List>
              </Boundary>
            </>
          ) : (
            <HanichHelpActions help={help} />
          )
        }
        ref={headerRef}
        sx={{
          transition: "top 0.2s ease-in-out",
          position: "sticky",
          top: singular ? 0 : show ? 0 : -height,
          left: 0,
          zIndex: 100,
          alignContent: "center",
          pb: 1,
          pt: help.for_exercise ? 0.5 : 1,
          boxShadow: `0px 15px 10px -15px ${theme.palette.background.paper}`,
          borderTop: help.for_exercise
            ? `4px solid ${help.for_exercise.parent_subject_color}`
            : "initial",
          boxSizing: "border-box",
          background: singular
            ? theme.palette.background.paper
            : theme.palette.grey[900],
        }}
      />
      <CardContent sx={{ flexGrow: 1 }}>
        <Stack
          sx={{ width: "100%" }}
          spacing={2}
          justifyContent="flex-start"
          direction="column"
        >
          {help.responses.map((response) => (
            <Boundary ui spinner key={response.id}>
              <HelpResponse
                response={response}
                parentId={help.id}
                userId={help.user}
              >
                {(onClose) =>
                  help.help_type == HelpTypeEnum.Chat ? (
                    <ChatResponseEdit
                      id={response.id}
                      parentId={help.id}
                      onCancel={onClose}
                      onUpdate={() => {
                        onClose();
                      }}
                    />
                  ) : (
                    <HelpResponseEdit
                      id={response.id}
                      parentId={help.id}
                      onCancel={onClose}
                      onUpdate={() => {
                        onClose();
                      }}
                      gender={user.gender}
                    />
                  )
                }
              </HelpResponse>
            </Boundary>
          ))}
          <div
            ref={sentinelRef}
            style={{ height: "1px", width: "100%", margin: 0 }}
          />
        </Stack>
      </CardContent>

      {editable ? (
        <CardActions
          sx={{
            boxShadow: `0px 15px 10px 15px ${theme.palette.background.paper}`,
            position: singular ? "initial" : "sticky",
            bottom: 0,
            zIndex: 100,
            background: singular
              ? theme.palette.background.paper
              : theme.palette.grey[900],
          }}
        >
          {help.help_type == HelpTypeEnum.Chat ? (
            <ChatResponseCreate
              parentId={help.id}
              onCreate={isChecker ? toggleEditing : updateScroll}
              onCancel={isChecker ? toggleEditing : undefined}
            />
          ) : (
            <HelpResponseCreate
              parentId={help.id}
              onCreate={isChecker ? toggleEditing : updateScroll}
              onCancel={isChecker ? toggleEditing : undefined}
              gender={user.gender}
              aiDraftEligible={help.help_type == HelpTypeEnum.Exercise}
            />
          )}
        </CardActions>
      ) : (
        <Grid sx={{ m: 2, textAlign: "center" }}>
          <ThreadResponse
            isActive={isActive}
            checkerId={help.checker}
            checkerName={`${help.checker_first_name} ${help.checker_last_name}`}
            onClick={() => {
              toggleEditing();
              setTimeout(() => {
                if (scrollableRef.current) {
                  scrollableRef.current.scrollTop =
                    scrollableRef.current.scrollHeight + 200;
                }
              }, 500);
            }}
            showPopupOnOverride
          />
        </Grid>
      )}
    </Grid>
  );
};
