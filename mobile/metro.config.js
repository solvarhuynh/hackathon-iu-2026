const { getDefaultConfig } = require("expo/metro-config");
const { request } = require("node:https");
const config = getDefaultConfig(__dirname);
// Expo Go calls HTTPS directly. The development web preview has its own origin.
// Forward only the two ticket operations, never cookies or arbitrary URLs.
config.server.enhanceMiddleware = (metro) => (req, res, next) => {
  if (
    !["/api/ticket", "/api/ticket?plan=true"].includes(req.url) ||
    !["GET", "POST"].includes(req.method)
  )
    return metro(req, res, next);
  const headers = { authorization: req.headers.authorization ?? "" };
  if (req.method === "POST") {
    headers["content-type"] = "application/json";
    headers["content-length"] = req.headers["content-length"] ?? "0";
  }
  const proxy = request(
    new URL(
      req.url,
      "https://buinguyennguyenkhang03102006--seamnest.us-east.modal.run",
    ),
    { method: req.method, headers },
    (r) => {
      res.writeHead(r.statusCode, {
        "content-type": "application/json",
        "cache-control": "no-store",
      });
      r.pipe(res);
    },
  );
  proxy.on("error", () => {
    res.writeHead(502);
    res.end();
  });
  req.pipe(proxy);
};
module.exports = config;
