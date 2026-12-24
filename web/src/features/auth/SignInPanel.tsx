import { Banner } from "@astryxdesign/core/Banner";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";

import { GoogleButton } from "./GoogleButton";
import { readSignInError } from "./signInError";
import { useGoogleSignIn } from "./useGoogleSignIn";

export function SignInPanel() {
  const { status, signIn } = useGoogleSignIn();
  const error = readSignInError(window.location.search);

  return (
    <div className="flex w-full max-w-md flex-col items-center gap-3">
      {error && <Banner status="error" role="alert" title={error.title} description={error.description} />}
      {/* GitHub, GitLab, Bitbucket and Azure DevOps buttons stack here. */}
      <div className="flex flex-col items-stretch gap-3">
        <GoogleButton isLoading={status === "loading"} onClick={() => void signIn()} />
      </div>
      <div role="status" className="w-full empty:hidden">
        {status === "unavailable" && (
          <Banner
            status="info"
            title="Sign-in is not available yet"
            description="We have not built the sign-in service yet. You see this message only in development."
          />
        )}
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
