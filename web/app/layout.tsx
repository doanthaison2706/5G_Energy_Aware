import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./viewer.css";

export const metadata: Metadata = {
  title: "5G Energy | Indoor Viewer",
  description: "Viewer 3D cho snapshot Indoor Hotspot.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="vi"><body>{children}</body></html>;
}
