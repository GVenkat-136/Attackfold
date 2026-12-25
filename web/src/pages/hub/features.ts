export const FEATURES = {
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
