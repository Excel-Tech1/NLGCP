import type { Metadata } from "next";
import { PortalForgotPasswordPage } from "../../../components/portal/auth/ForgotPasswordPage";

export const metadata: Metadata = {
  title: "Reset access",
};

export default function ForgotPasswordPage() {
  return <PortalForgotPasswordPage />;
}
