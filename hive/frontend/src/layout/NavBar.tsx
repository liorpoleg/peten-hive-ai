import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Grid from "@mui/material/Grid";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";

import { useAuth } from "src/routes/login/-components/hooks";

import { Account } from "./Account";
import { Logo } from "./Logo";
import { Navigation } from "./Navigation";

export const NavBar = () => {
  const theme = useTheme();
  const { token } = useAuth();
  return (
    <AppBar
      position="fixed"
      sx={{
        zIndex: theme.zIndex.appBar,
        height: theme.navBarHeight,
        boxShadow: "none",
        backgroundColor: import.meta.env.HIVE_APPBAR_COLOR,
        overflowX: "auto",
        overflowY: "hidden",
        "&::-webkit-scrollbar": { display: "none" },
        px: 2,
      }}
    >
      <Grid container direction="row" alignItems="center">
        <Grid size={{ xs: 0, md: 2 }} sx={{ display: { xs: "none", md: "block" } }}>
          <Box>
            <Logo auth={!!token} />
          </Box>
        </Grid>
        {token && (
          <>
            <Grid size="grow">
              <Navigation />
            </Grid>
            <Grid size="auto">
              <Stack direction="row" justifyContent="end">
                <Account />
              </Stack>
            </Grid>
          </>
        )}
      </Grid>
    </AppBar>
  );
};
