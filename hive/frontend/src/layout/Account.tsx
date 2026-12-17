import AccountCircle from "@mui/icons-material/AccountCircle";
import KeyIcon from "@mui/icons-material/Key";
import LogoutIcon from "@mui/icons-material/Logout";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import MenuItem from "@mui/material/MenuItem";
import { useNavigate } from "@tanstack/react-router";
import { useState } from "react";

import { Boundary } from "src/components/Boundary";
import { ClosableDialog } from "src/components/ClosableDialog";
import { MessagePrompt } from "src/components/MessagePrompt";
import { useAuth, useImmutableUserData } from "src/routes/login/-components/hooks";

import { AISettings } from "./AISettings";
import { AppInfo } from "./AppInfo";
import { ChangePassword } from "./ChangePassword";
import { Filters } from "./Filters";
import { HanichButtons } from "./HanichButtons";
import { AppBarMenu } from "./Menu";
import { Monitor } from "./Monitor";
import { Notifications } from "./notifications/Notifications";
import { ToiletDialog } from "./ToiletDialog";

export const Account = () => {
  const { display_name, isSegel, isChecker, isHanich, teacher } =
    useImmutableUserData();

  const { logout } = useAuth();
  const navigate = useNavigate();
  const [isChangingPassword, setIsChangingPassword] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");

  return (
    <>
      {!teacher && (
        <Boundary ui>
          {isHanich && <HanichButtons />}
          {isChecker && <Filters />}
          <Notifications />
          <ToiletDialog />
        </Boundary>
      )}
      {isSegel && <Monitor />}
      {isSegel && import.meta.env.HIVE_ENABLE_AI === "True" && <AISettings />}
      {isSegel && <AppInfo />}
      <AppBarMenu icon={<AccountCircle />} title="Account">
        {(handleClose) => [
          <MenuItem disabled key="welcome">
            Welcome, {display_name}!
          </MenuItem>,
          import.meta.env.HIVE_ENABLE_PW_CHANGE == "True" ? (
            <MenuItem
              onClick={() => {
                setIsChangingPassword(true);
                handleClose();
              }}
              key="password"
            >
              <ListItemIcon>
                <KeyIcon fontSize="small" />
              </ListItemIcon>
              <ListItemText>Change Password</ListItemText>
            </MenuItem>
          ) : null,
          <MenuItem
            key="logout"
            onClick={() => {
              logout();
              navigate({
                to: "/login",
                search: {
                  returnUrl: undefined,
                  registered: undefined,
                },
              });
            }}
          >
            <ListItemIcon>
              <LogoutIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>Logout</ListItemText>
          </MenuItem>,
        ]}
      </AppBarMenu>
      <ClosableDialog
        open={isChangingPassword}
        onClose={() => {
          setIsChangingPassword(false);
        }}
        name="Change Password"
      >
        <ChangePassword
          onSuccess={() => {
            setIsChangingPassword(false);
            setSuccessMessage("Your password has been changed!");
          }}
          onCancel={() => {
            setIsChangingPassword(false);
          }}
        />
      </ClosableDialog>
      <MessagePrompt
        message={successMessage}
        onClose={() => {
          setSuccessMessage("");
        }}
        severity="success"
      />
    </>
  );
};
