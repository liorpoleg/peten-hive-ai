import { Outlet, createLazyFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";

import { Clearance } from "src/backend/api/core.enums";
import { Protector } from "src/routes/login/-components/Protector";
import { getTitle } from "src/utils/getTitle";

const ScheduleLayout = () => {
  const { date } = Route.useSearch();
  useEffect(() => {
    const title = date ? `Schedule - ${date}` : "Schedule";
    document.title = getTitle(title);
  }, [date]);

  return (
    <Protector preventClearance={Clearance.Checker}>
      <Outlet />
    </Protector>
  );
};

export const Route = createLazyFileRoute("/schedule")({
  component: ScheduleLayout,
});
