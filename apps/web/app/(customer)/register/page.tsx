import type { Metadata } from "next";
import { PortalRegisterPage } from "../../../components/portal/auth/RegisterPage";

export const metadata: Metadata = {
  title: "Create account",
};

export default function RegisterPage() {
  return <PortalRegisterPage />;
}
