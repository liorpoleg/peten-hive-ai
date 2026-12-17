export const parseOptionalInt = (number?: string | null) => {
  if (!number) return undefined;
  const value = /^\d+$/.exec(number);
  if (!value) return undefined;
  return parseInt(value[0]);
};
