import "./wdyr";
import CssBaseline from "@mui/material/CssBaseline";
import { ThemeProvider } from "@mui/material/styles";
import { AdapterDateFns } from "@mui/x-date-pickers/AdapterDateFns";
import { LocalizationProvider } from "@mui/x-date-pickers/LocalizationProvider";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider, createRouter } from "@tanstack/react-router";
import { StrictMode, useContext } from "react";
import ReactDOM from "react-dom/client";
import { Provider as ReduxProvider } from "react-redux";
import { PersistGate } from "redux-persist/integration/react";

import store, { persistor } from "src/store/index";

import { Clearance } from "./backend/api/core.enums";
import { NotFound } from "./components/NotFound";
import { PowerSyncProvider } from "./powersync/PowerSyncProvider";
import { TokenContext } from "./routes/login/-components/TokenContext";
import { TokenProvider } from "./routes/login/-components/TokenProvider";
import { routeTree } from "./routeTree.gen";
import { theme } from "./theme";

// Create the query client
const queryClient = new QueryClient({
    defaultOptions: {
      queries: { networkMode: "always" },
      mutations: { networkMode: "always" },
    },
  }),
  // Create a new router instance
  router = createRouter({
    scrollRestoration: true,
    routeTree,
    context: {
      clearance: Clearance.Logged_Out,
    },
    defaultNotFoundComponent: () => <NotFound />,
  });

// Register the router instance for type safety
declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}

// Render the app
// eslint-disable-next-line @typescript-eslint/no-non-null-assertion
const rootElement = document.getElementById("root")!;
if (!rootElement.innerHTML) {
  const root = ReactDOM.createRoot(rootElement);
  const RouterApp = () => {
    const context = useContext(TokenContext);

    if (!context) {
      throw new Error("Token must be used within a TokenProvider");
    }
    return (
      <RouterProvider router={router} context={{ clearance: context.clearance }} />
    );
  };

  if (import.meta.env.DEV && import.meta.env.HIVE_RUN_WITH_WDYR) {
    // @ts-expect-error whyDidYouRender is added on top of root for wdyr
    root.whyDidYouRender = true;
  }
  root.render(
    <StrictMode>
      <ReduxProvider store={store}>
        <PersistGate loading={null} persistor={persistor}>
          <QueryClientProvider client={queryClient}>
            <LocalizationProvider dateAdapter={AdapterDateFns}>
              <ThemeProvider theme={theme}>
                <CssBaseline enableColorScheme />
                <TokenProvider>
                  <PowerSyncProvider>
                    <RouterApp />
                  </PowerSyncProvider>
                </TokenProvider>
              </ThemeProvider>
            </LocalizationProvider>
          </QueryClientProvider>
        </PersistGate>
      </ReduxProvider>
    </StrictMode>,
  );
}
