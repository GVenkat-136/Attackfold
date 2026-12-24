import { Link } from "@astryxdesign/core/Link";

export function Footer() {
  return (
    <footer className="w-full border-t border-border px-4 py-6">
      <nav aria-label="Footer" className="flex flex-wrap justify-center gap-6">
        <Link href="/terms">Terms</Link>
        <Link href="/privacy">Privacy Policy</Link>
        <Link href="/contact">Contact</Link>
      </nav>
    </footer>
  );
}
