import { LandingPage } from "./pages/landing/LandingPage";
import { NotPublishedPage } from "./pages/NotPublishedPage";

// Placeholders until the legal and contact text exists.
const UNPUBLISHED: Record<string, string> = {
  "/terms": "Terms",
  "/privacy": "Privacy Policy",
  "/contact": "Contact",
};

export function App() {
  const title = UNPUBLISHED[window.location.pathname];
  return title ? <NotPublishedPage title={title} /> : <LandingPage />;
}
