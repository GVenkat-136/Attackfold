import { Banner } from "@astryxdesign/core/Banner";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";

import { GoogleButton } from "./GoogleButton";
import { readSignInError } from "./signInError";
import { useGoogleSignIn } from "./useGoogleSignIn";

export function SignInPanel({ isServiceDown }: { isServiceDown: boolean }) {
  const { isLoading, signIn } = useGoogleSignIn();
  const error = readSignInError(window.location.search);

  return (
    <div className="flex w-full max-w-md flex-col items-center gap-3">
      {error && <Banner status="error" role="alert" title={error.title} description={error.description} />}
      {isServiceDown && (
        <Banner
          status="warning"
          role="alert"
          title="We cannot reach the sign-in service"
          description="Wait a moment, then reload the page."
        />
      )}
      {/* GitHub, GitLab, Bitbucket and Azure DevOps buttons stack here. */}
      <div className="flex flex-col items-stretch gap-3">
        <GoogleButton isLoading={isLoading} onClick={signIn} />
      </div>
      <Text as="p" type="supporting" color="secondary" justify="center" display="block">
        By continuing, you agree to the <Link href="/terms" type="inherit" hasUnderline>
          Terms
        </Link> and{" "}
        <Link href="/privacy" type="inherit" hasUnderline>
          Privacy Policy
        </Link>.
      </Text>
    </div>
  );
}
