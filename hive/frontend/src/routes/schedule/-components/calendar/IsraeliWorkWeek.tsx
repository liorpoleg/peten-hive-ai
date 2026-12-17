import {
  type DateLocalizer,
  type NavigateAction,
  type TimeGridProps,
  type TitleOptions,
} from "react-big-calendar";
import TimeGrid from "react-big-calendar/lib/TimeGrid";
import Week from "react-big-calendar/lib/Week";

import type { JSX } from "react";

const workWeekRange = (
  date: Date,
  { localizer }: { localizer: DateLocalizer },
): Date[] =>
  Week.range(date, { localizer }).filter((d) => ![5, 6].includes(d.getDay()));

export const IsraeliWorkWeek = (
  props: TimeGridProps & {
    date: Date;
    localizer: DateLocalizer;
    min?: Date;
    max?: Date;
    scrollToTime?: Date;
  },
): JSX.Element => {
  const { date, localizer, ...rest } = props;

  return (
    <TimeGrid
      {...rest}
      range={workWeekRange(date, props)}
      localizer={localizer}
      enableAutoScroll
      eventOffset={15}
    />
  );
};

IsraeliWorkWeek.range = workWeekRange;

IsraeliWorkWeek.navigate = (
  date: Date,
  action: NavigateAction,
  { localizer }: { localizer: DateLocalizer },
): Date => Week.navigate(date, action, { localizer });

IsraeliWorkWeek.title = (date: Date, options: TitleOptions): string => {
  const { localizer }: { localizer: DateLocalizer } = options as unknown as {
    localizer: DateLocalizer;
  };
  const range = workWeekRange(date, { localizer });
  const start = range[0];
  const end = range[range.length - 1];

  return localizer.format({ start, end }, "dayRangeHeaderFormat");
};
