import type { Compliance, Criticality, DataType, Lifecycle } from "../../types/api.ts";

export const CRITICALITY_NAMES: Record<Criticality, string> = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
};

export const LIFECYCLE_NAMES: Record<Lifecycle, string> = {
  development: "In Development",
  live: "Live",
  retiring: "Being Retired",
};

export const DATA_NAMES: Record<DataType, string> = {
  personal: "Personal",
  payment: "Payment",
  health: "Health",
  credentials: "Login Details",
  none: "None",
};

export const COMPLIANCE_NAMES: Record<Compliance, string> = {
  owasp_top_10: "OWASP Top 10",
  pci_dss: "PCI DSS",
  soc_2: "SOC 2",
  iso_27001: "ISO 27001",
  hipaa: "HIPAA",
  gdpr: "GDPR",
};

// One plain line for each card.
export const CRITICALITY_HELP: Record<Criticality, string> = {
  critical: "The business stops without it.",
  high: "An outage or leak would hurt customers.",
  medium: "Important, but there is a workaround.",
  low: "Little harm if it fails.",
};

export const LIFECYCLE_HELP: Record<Lifecycle, string> = {
  development: "Being built. Not used by customers yet.",
  live: "In use today.",
  retiring: "Being shut down or replaced.",
};

export const DATA_HELP: Record<DataType, string> = {
  personal: "Names, emails, addresses.",
  payment: "Cards and bank details.",
  health: "Medical or insurance records.",
  credentials: "Passwords, keys, sign-in data.",
  none: "No sensitive data.",
};

export const COMPLIANCE_HELP: Record<Compliance, string> = {
  owasp_top_10: "The most common web app risks.",
  pci_dss: "Required when handling card payments.",
  soc_2: "Security controls for service companies.",
  iso_27001: "An international security standard.",
  hipaa: "United States health data rules.",
  gdpr: "European Union privacy law.",
};

/** "None" cannot be chosen together with a kind of data. The last pick wins. */
export function pickData(before: DataType[], next: DataType[]): DataType[] {
  if (next.includes("none") && !before.includes("none")) return ["none"];
  return next.filter((type) => type !== "none");
}

export const splitTags = (text: string) =>
  text.split(",").map((tag) => tag.trim()).filter(Boolean);
