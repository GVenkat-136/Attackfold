import { Button } from "@astryxdesign/core/Button";

import googleLogo from "../../assets/google/g-logo.png";
import "./googleButton.css";

type Props = { isLoading: boolean; onClick: () => void };

// Colors, size and spacing follow Google's "Sign in with Google" branding
// guidelines. Do not restyle them to match our theme.
export function GoogleButton({ isLoading, onClick }: Props) {
  return (
    <Button
      label="Continue with Google"
      className="google-button"
      isLoading={isLoading}
      onClick={onClick}
      icon={<img src={googleLogo} alt="" className="h-5 w-auto" />}
    />
  );
}
