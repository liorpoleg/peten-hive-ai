declare module "react-big-calendar/lib/TimeGrid" {
  import type { ComponentType } from "react";

  const TimeGrid: ComponentType<Record<string, unknown>>;
  // eslint-disable-next-line import/no-default-export
  export default TimeGrid;
}

declare module "react-big-calendar/lib/Week" {
  import type { DateLocalizer, NavigateAction } from "react-big-calendar";

  const Week: {
    range: (date: Date, options: { localizer: DateLocalizer }) => Date[];
    navigate: (
      date: Date,
      action: NavigateAction,
      options: { localizer: DateLocalizer },
    ) => Date;
  };
  // eslint-disable-next-line import/no-default-export
  export default Week;
}
