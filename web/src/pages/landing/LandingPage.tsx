import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";

import { SignInPanel } from "../../features/auth/SignInPanel";
import { FeaturePoints } from "../../features/landing/FeaturePoints";
import { Footer } from "../../features/landing/Footer";
import { TechStrip } from "../../features/landing/TechStrip";

export function LandingPage({ isServiceDown }: { isServiceDown: boolean }) {
  return (
    <div className="flex min-h-screen flex-col bg-body text-primary">
      <header className="px-4 py-4 sm:px-8">
        <Text weight="bold" size="lg">
          Attackfold
        </Text>
      </header>
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col items-center gap-16 px-4 pb-16">
        <section className="flex w-full flex-col items-center gap-4 pt-4 sm:pt-12">
          <Heading level={1} type="display-2" justify="center" textWrap="balance">
            Security Testing for Mobile, Web, API, Infrastructure and AI
          </Heading>
          <Text as="p" size="lg" color="secondary" justify="center" display="block">
            Confirmed findings are shown with proof, not guesses.
          </Text>
          <SignInPanel isServiceDown={isServiceDown} />
          <Text as="p" justify="center" display="block">
            Every new Hub starts with a 14-day Pro trial. No card needed.
          </Text>
        </section>
        <FeaturePoints />
        <TechStrip />
      </main>
      <Footer />
    </div>
  );
}
