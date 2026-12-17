import Box from "@mui/material/Box";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";
import {
  Outlet,
  createRootRouteWithContext,
  redirect,
} from "@tanstack/react-router";
import { TanStackRouterDevtools } from "@tanstack/react-router-devtools";
import { Suspense } from "react";

import { Clearance } from "src/backend/api/core.enums";
import { Boundary } from "src/components/Boundary";
import { NavBar } from "src/layout/NavBar";

import { useAuthManagement } from "./login/-components/hooks";

const Layout = () => {
  useAuthManagement();

  return (
    <Boundary>
      <NavBar />
      <Box sx={{ marginTop: (theme) => `${theme.navBarHeight}px`, px: 5, py: 3 }}>
        <Boundary>
          <Outlet />
        </Boundary>
      </Box>
      <ReactQueryDevtools />
      <Suspense>
        <TanStackRouterDevtools />
      </Suspense>
    </Boundary>
  );
};

interface TokenContext {
  clearance: Clearance | undefined;
}

export const Route = createRootRouteWithContext<TokenContext>()({
  component: Layout,
  beforeLoad: ({ context, location }) => {
    if (
      context.clearance == Clearance.Logged_Out &&
      !location.pathname.startsWith("/login")
    ) {
      throw redirect({
        to: "/login",
        search: {
          returnUrl: location.href,
          registered: undefined,
        },
      });
    }
  },
});
