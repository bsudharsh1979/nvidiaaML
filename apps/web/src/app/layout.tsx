import type { Metadata } from "next";
import "./globals.css";
import { Nav } from "@/components/Nav";

export const metadata: Metadata = {
  title: "Adversarial Twin Academy",
  description: "A digital-twin technical learning platform for adversarial ML & AI security.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>
        <div className="flex">
          <Nav />
          <main className="h-screen flex-1 overflow-y-auto">
            <div className="mx-auto max-w-6xl p-6">{children}</div>
            <p className="px-6 pb-6 text-[11px] text-ink-soft">
              Not affiliated with or endorsed by NVIDIA. Course notebooks in{" "}
              <code>course-materials/</code> are bring-your-own NVIDIA DLI content (personal-use
              license). App explanations are original teaching text.
            </p>
          </main>
        </div>
      </body>
    </html>
  );
}
