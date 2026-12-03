import { readFileSync } from "node:fs";
import { ENV_FILE } from "./global-setup";

export interface StackEnvironment {
  stack_id: string;
  ports: Record<string, number>;
  urls: Record<string, string>;
  credentials_path: string;
  api_key: string;
  database_path: string;
  log_dir: string;
}

interface StackCredentials {
  api_key?: string;
}

/** Read the generated environment file and its ephemeral credentials. */
export function readStack(): StackEnvironment {
  const env = JSON.parse(readFileSync(ENV_FILE, "utf-8")) as Omit<
    StackEnvironment,
    "api_key"
  > & { api_key?: string };
  let apiKey = env.api_key ?? "";
  if (!apiKey && env.credentials_path) {
    const credentials = JSON.parse(
      readFileSync(env.credentials_path, "utf-8"),
    ) as StackCredentials;
    apiKey = credentials.api_key ?? "";
  }
  return { ...env, api_key: apiKey };
}
