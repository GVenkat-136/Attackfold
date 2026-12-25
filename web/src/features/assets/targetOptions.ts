import type { AnyIcon } from "../shell/icons";
import type { AssetKind, Category, TargetRequest, TargetType } from "../../types/api.ts";
import { KIND_SCANS } from "./assetOptions.ts";

export const CATEGORY_NAMES: Record<Category, string> = {
  web_application: "Web Application",
  api: "API",
  mobile_application: "Mobile Application",
  infrastructure: "Infrastructure",
  ai_application: "AI / LLM Application",
  code_project: "Library or Tool",
};

export const CATEGORY_ICONS: Record<Category, AnyIcon> = {
  web_application: "web",
  api: "api",
  mobile_application: "mobile",
  infrastructure: "server",
  ai_application: "ai",
  code_project: "package",
};

export const TYPE_ICONS: Record<TargetType, AnyIcon> = {
  repository: "repository",
  web: "web",
  api: "api",
  mobile_build: "mobile",
  cloud_account: "server",
  ai_endpoint: "ai",
  image: "package",
  network: "server",
};

export const CATEGORY_HELP: Record<Category, string> = {
  web_application: "A site or web app, its code and where it runs.",
  api: "A REST or GraphQL interface.",
  mobile_application: "An Android or iOS app.",
  infrastructure: "Cloud accounts and the code that builds them.",
  ai_application: "A chat app, retrieval system or agent.",
  code_project: "Code that is not a running app, such as a library, SDK or command-line tool.",
};

export const TYPE_NAMES: Record<TargetType, string> = {
  repository: "Repository",
  web: "Web App",
  api: "API",
  mobile_build: "Mobile Build",
  cloud_account: "Cloud Account",
  network: "Network",
  image: "Container Image",
  ai_endpoint: "AI Endpoint",
};

export const ADDRESS_LABELS: Record<TargetType, string> = {
  repository: "Repository URL",
  web: "Web App Address",
  api: "API Address",
  mobile_build: "Package ID or Bundle ID",
  cloud_account: "Account ID",
  network: "Address",
  image: "Image",
  ai_endpoint: "Endpoint Address",
};

export const KIND_OF_TYPE: Record<TargetType, AssetKind> = {
  repository: "repository",
  web: "web_app",
  api: "api",
  mobile_build: "mobile_app",
  cloud_account: "cloud_account",
  network: "cloud_account",
  image: "cloud_account",
  ai_endpoint: "ai_model",
};

export function emptyTarget(type: TargetType): TargetRequest {
  return {
    type,
    address: "",
    platform: null,
    branch: null,
    environment: null,
    exposure: null,
    scan_types: KIND_SCANS[KIND_OF_TYPE[type]],
    verify_secrets: false,
    component: "",
  };
}

/** What is wrong with a target before it is sent, or null. The server checks again. */
export function targetProblem(target: TargetRequest): string | null {
  const type = target.type;
  if (!target.address.trim()) return `Enter the ${ADDRESS_LABELS[type]}.`;
  if (type === "mobile_build" && !target.platform) return "Choose a platform.";
  if (type === "cloud_account" && !target.platform) return "Choose a provider.";
  if (target.scan_types.length === 0) return "Choose at least one scan type.";
  return null;
}

/** The first address, and how many more there are. An empty Asset says so. */
export function targetSummary(asset: { target: string; target_count: number }): string {
  if (asset.target_count === 0) return "Not set up";
  return asset.target_count > 1 ? `${asset.target} and ${asset.target_count - 1} more` : asset.target;
}
