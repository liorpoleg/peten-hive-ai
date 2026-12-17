import { useAuth } from "src/routes/login/-components/hooks";
export interface GenericError {
  status?: number;
  type?: string;
  errors: {
    code: string;
    detail: string;
    attr?: string | null;
  }[];
}

interface Data<T> {
  url: string;
  method: "GET" | "POST" | "PUT" | "DELETE" | "PATCH";
  params?: any;
  headers?: any;
  signal?: AbortSignal;
  data?: unknown;
  responseType?: T extends Blob ? "blob" : string;
}
type Fetcher<T> = (data: Data<T>) => Promise<T>;

export const fetcher = async <T>({
  url,
  method,
  params,
  headers,
  signal,
  data,
  responseType,
  token,
  logout,
}: Data<T> & {
  token?: string | undefined;
  logout: () => void;
}) => {
  // eslint-disable-next-line @typescript-eslint/no-unsafe-argument
  const queryString = params ? new URLSearchParams(params).toString() : "";
  const query = queryString ? `?${queryString}` : "";
  // W3C traceparent header — links browser requests to backend traces in Grafana Tempo
  const traceId = Array.from(crypto.getRandomValues(new Uint8Array(16)))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
  const spanId = Array.from(crypto.getRandomValues(new Uint8Array(8)))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");

  const response = await fetch(`${url}${query}`, {
    signal,
    method,
    body: data ? JSON.stringify(data) : undefined,
    // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment
    headers: {
      authorization: token ? `Bearer ${token}` : undefined,
      traceparent: `00-${traceId}-${spanId}-01`,
      ...headers,
    },
  });

  if (!response.ok) {
    let error: GenericError;
    try {
      if (Number(response.headers.get("content-length")) == 0) {
        error = {
          status: response.status,
          errors: [{ code: "error", detail: response.statusText }],
        };
      } else {
        const payload = (await response.json()) as GenericError;
        if (
          response.status == 401 &&
          payload.errors.find(
            ({ code }) => code == "token_not_valid" || code == "not_authenticated",
          )
        ) {
          logout();
          error = {
            status: 419,
            type: "client_error",
            errors: [{ code: "error", detail: "Logged out" }],
          };
        } else {
          error = { status: response.status, ...payload };
        }
      }
    } catch (e) {
      error = {
        status: 500,
        type: "client_error",
        errors: [
          {
            code: "error",
            detail:
              e instanceof Error
                ? `Unexpected error (${e.message})`
                : "Unexpected error",
          },
        ],
      };
    }
    // eslint-disable-next-line @typescript-eslint/only-throw-error
    throw error;
  }

  const length = response.headers.get("content-length");
  if (length != null) {
    if (parseInt(length) > 0) {
      if (responseType != "blob") {
        return (await response.json()) as T;
      } else {
        return (await response.blob()) as T;
      }
    }
  }
  return {} as T;
};

export const useFetcher = <T>(): Fetcher<T> => {
  const { token, logout } = useAuth();
  return async ({ url, method, params, headers, signal, data, responseType }) =>
    fetcher({
      url,
      method,

      params,

      headers,
      signal,
      data,
      responseType,
      token: token?.access,
      logout,
    });
};
