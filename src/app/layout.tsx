import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Raiz — commerce intelligence",
  description: "Painel local demonstrativo com dados de e-commerce fictícios.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="pt-BR"><body>{children}</body></html>;
}
