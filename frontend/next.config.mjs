/** @type {import('next').NextConfig} */
const rawBackend =
  process.env.BACKEND_URL ||
  process.env.BACKEND_HOST ||
  process.env.NEXT_PUBLIC_API_URL ||
  "";

const backendOrigin = rawBackend
  ? rawBackend.startsWith("http://") || rawBackend.startsWith("https://")
    ? rawBackend.replace(/\/+$/, "")
    : `https://${rawBackend.replace(/\/+$/, "")}`
  : "http://127.0.0.1:8000";

const nextConfig = {
  async rewrites() {
    return [
      {
        source: "/backend/:path*",
        destination: `${backendOrigin}/:path*`,
      },
    ];
  },
};

export default nextConfig;
