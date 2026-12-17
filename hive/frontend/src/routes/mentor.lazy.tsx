import { Outlet, createLazyFileRoute } from "@tanstack/react-router";

import { Clearance } from "src/backend/api/core.enums";
import { Protector } from "src/routes/login/-components/Protector";

import { MentorNavBar } from "./mentor/-components/MentorNavBar";

export const Route = createLazyFileRoute("/mentor")({
  component: () => (
    <Protector requiredClearance={Clearance.Segel}>
      <MentorNavBar>
        <Outlet />
      </MentorNavBar>
    </Protector>
  ),
});
