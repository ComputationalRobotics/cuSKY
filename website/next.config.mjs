/** cuSKY website: a static site (next build writes out/). Local preview only; nothing here deploys it. */
const nextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  reactStrictMode: true,
  poweredByHeader: false,
};
export default nextConfig;
