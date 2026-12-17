import { isValid, parse } from "date-fns";

export const useDuration = (duration: string | null | undefined) => {
  if (!duration) return null;
  const parsed = parse(duration, "HH:mm:ss", new Date());
  if (!isValid(parsed)) return null;
  return parsed.getHours() * 3600 + parsed.getMinutes() * 60 + parsed.getSeconds();
};
