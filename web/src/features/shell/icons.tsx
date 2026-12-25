import {
  Activity,
  Bell,
  Boxes,
  Braces,
  ChevronsUpDown,
  CircleHelp,
  CreditCard,
  FileText,
  FolderGit2,
  GitPullRequest,
  Globe,
  Layers,
  LayoutGrid,
  MessageSquare,
  Package,
  Plug,
  Plus,
  Radar,
  Search,
  Server,
  Settings,
  ShieldAlert,
  SlidersHorizontal,
  Smartphone,
  Sparkles,
  User,
  Users,
  type LucideIcon,
} from "lucide-react";

import type { IconName } from "./navigation";

type Extra = "web" | "api" | "mobile" | "server" | "ai" | "package" | "repository";
export type AnyIcon = IconName | Extra;

// Every icon comes from Lucide, so they are drawn the same way everywhere.
const ICONS: Record<AnyIcon, LucideIcon> = {
  assets: Boxes,
  activity: Activity,
  reports: FileText,
  overview: LayoutGrid,
  members: Users,
  plan: CreditCard,
  integrations: Plug,
  sweeps: Radar,
  findings: ShieldAlert,
  fixes: GitPullRequest,
  assistant: MessageSquare,
  scopes: Layers,
  search: Search,
  bell: Bell,
  settings: Settings,
  preferences: SlidersHorizontal,
  help: CircleHelp,
  plus: Plus,
  chevrons: ChevronsUpDown,
  profile: User,
  web: Globe,
  api: Braces,
  mobile: Smartphone,
  server: Server,
  ai: Sparkles,
  package: Package,
  repository: FolderGit2,
};

export function NavIcon({ name }: { name: AnyIcon }) {
  const Icon = ICONS[name];
  return <Icon aria-hidden="true" size="1.125em" strokeWidth={1.75} />;
}

/** An icon in a soft square, to tell kinds of Asset apart. Decoration only. */
export function IconTile({ name, isActive }: { name: AnyIcon; isActive?: boolean }) {
  return (
    <span
      className={`flex size-9 shrink-0 items-center justify-center rounded-lg text-lg ${isActive ? "bg-accent text-on-accent" : "bg-accent-muted text-primary"}`}
    >
      <NavIcon name={name} />
    </span>
  );
}
