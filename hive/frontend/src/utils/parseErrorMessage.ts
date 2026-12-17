export const parseErrorMessage = (error: any) =>
  Object.prototype.hasOwnProperty.call(error, "message")
    ? // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
      parseZodErrorMessage(error.message)
    : Object.prototype.hasOwnProperty.call(error, "errors") &&
        // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
        error.errors.length > 0 &&
        // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
        Object.prototype.hasOwnProperty.call(error.errors[0], "detail")
      ? // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
        (error.errors[0].detail as string)
      : (error as string);

const parseZodErrorMessage = (message: any) => {
  try {
    // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment, @typescript-eslint/no-unsafe-argument
    const parsed = JSON.parse(message);
    if (
      Array.isArray(parsed) &&
      parsed.length > 0 &&
      Object.prototype.hasOwnProperty.call(parsed[0], "message") &&
      Object.prototype.hasOwnProperty.call(parsed[0], "path")
    ) {
      // eslint-disable-next-line @typescript-eslint/restrict-template-expressions, @typescript-eslint/no-unsafe-member-access
      return `URL parameter "${parsed[0].path}" invalid: ${parsed[0].message}`;
    }
    return message as string;
  } catch {
    return message as string;
  }
};

export const parseErrorCode = (error: any) =>
  Object.prototype.hasOwnProperty.call(error, "status")
    ? // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
      (error.status as number)
    : 500;
