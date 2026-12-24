import type { AssetKind, ScanType, VerificationStatus } from "../../types/api";

export const KIND_NAMES: Record<AssetKind, string> = {
  repository: "Repository",
  web_app: "Web App",
  api: "API",
  mobile_app: "Mobile App",
  cloud_account: "Cloud Account",
  ai_model: "AI Model",
};

export const SCAN_NAMES: Record<ScanType, string> = {
  secrets: "Secrets",
  dependencies: "Dependencies",
  code: "Code",
  containers_sbom: "Containers and SBOM",
  dynamic: "Dynamic Testing",
  mobile_analysis: "Mobile App Analysis",
  infrastructure: "Infrastructure",
  red_teaming: "Red Teaming",
};

// The server checks these too. This only decides what the form offers.
export const KIND_SCANS: Record<AssetKind, ScanType[]> = {
  repository: ["secrets", "dependencies", "code", "containers_sbom"],
  web_app: ["dynamic"],
  api: ["dynamic"],
  mobile_app: ["mobile_analysis"],
  cloud_account: ["infrastructure"],
  ai_model: ["red_teaming"],
};

export const TARGET_LABELS: Record<AssetKind, string> = {
  repository: "Repository URL",
  web_app: "Web App Address",
  api: "API Address",
  mobile_app: "Package ID or Bundle ID",
  cloud_account: "Account ID",
  ai_model: "Endpoint Address",
};

export const PLATFORM_OPTIONS: Partial<Record<AssetKind, { value: string; label: string }[]>> = {
  mobile_app: [
    { value: "android", label: "Android" },
    { value: "ios", label: "iOS" },
  ],
  cloud_account: [
    { value: "aws", label: "AWS" },
    { value: "azure", label: "Azure" },
    { value: "gcp", label: "Google Cloud" },
  ],
};

export const PROOF_NAMES: Record<VerificationStatus, string> = {
  unverified: "Not verified",
  checking: "Checking",
  verified: "Verified",
  failed: "Verification failed",
};
