import type { Metadata } from "next";
import { PortalLoginPage } from "../../../components/portal/auth/LoginPage";

export const metadata: Metadata = {
  title: "Sign in",
};

export default function LoginPage() {
  return <PortalLoginPage />;
}
