import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Allow the audio worklet to be served correctly
  async headers() {
    return [
      {
        source: "/audio/:path*",
        headers: [
          { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
          { key: "Cross-Origin-Embedder-Policy", value: "require-corp" },
        ],
      },
    ];
  },
};

export default nextConfig;
