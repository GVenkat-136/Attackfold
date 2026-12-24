export const FEATURES = {
  sweeps: {
    title: "Sweeps",
    summary: "A Sweep is one scan run for a version. You cannot run a Sweep yet.",
    planned: ["Start a Sweep on an Asset", "Live progress and logs", "Compare two versions"],
  },
  findings: {
    title: "Findings",
    summary: "Findings come from Sweeps, so there are none to show yet.",
    planned: ["Evidence next to every explanation", "Severity, status and history", "Export as JSON or SARIF"],
  },
  fixes: {
    title: "Fix Pull Requests",
    summary: "Attackfold cannot open pull requests yet.",
    planned: ["Request a fix for a finding", "Follow each pull request", "A person always merges"],
  },
  assistant: {
    title: "Assistant",
    summary: "The assistant is not available yet.",
    planned: ["Ask questions about your Scopes", "Answers limited to what you can access"],
  },
  integrations: {
    title: "Integrations",
    summary: "No tools can be connected yet.",
    planned: ["Git providers", "Slack and Jira", "Rules for which events to send"],
  },
} satisfies Record<string, { title: string; summary: string; planned: string[] }>;

export type FeatureName = keyof typeof FEATURES;
