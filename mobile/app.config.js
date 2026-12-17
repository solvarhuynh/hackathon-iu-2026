module.exports = ({ config }) => ({
  ...config,
  ...(process.env.SEAMNEST_EXPORT === "1"
    ? { experiments: { baseUrl: "/mobile" } }
    : {}),
});
