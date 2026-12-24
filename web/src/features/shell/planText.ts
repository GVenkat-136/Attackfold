export function planText(plan: string, trialEndsAt: string | null): string {
  const name = plan === "pro" ? "Pro" : "Free";
  if (!trialEndsAt) return `${name} plan`;
  const ends = new Date(trialEndsAt).toLocaleDateString("en-US", { dateStyle: "medium" });
  return `${name} trial, ends ${ends}`;
}
