const fs = require("node:fs");
const path = require("node:path");

const SERVER_QUERY_URL = "http://jvQuant.com/query/server";

function readEnvValue(key, envFilePath = path.resolve(process.cwd(), ".env")) {
  if (process.env[key]) {
    return process.env[key];
  }

  if (!fs.existsSync(envFilePath)) {
    return "";
  }

  const content = fs.readFileSync(envFilePath, "utf8");
  for (const rawLine of content.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#")) {
      continue;
    }

    const separatorIndex = line.indexOf("=");
    if (separatorIndex === -1) {
      continue;
    }

    const currentKey = line.slice(0, separatorIndex).trim();
    if (currentKey !== key) {
      continue;
    }

    let value = line.slice(separatorIndex + 1).trim();
    if (
      (value.startsWith('"') && value.endsWith('"')) ||
      (value.startsWith("'") && value.endsWith("'"))
    ) {
      value = value.slice(1, -1);
    }

    return value;
  }

  return "";
}

async function queryBusinessServer({ market, type, tokenEnvKey = "JVQUANT_TOKEN" }) {
  if (!market) {
    throw new Error("market is required");
  }
  if (!type) {
    throw new Error("type is required");
  }

  const token = readEnvValue(tokenEnvKey);
  if (!token) {
    throw new Error(`Missing token in .env. Expected key: ${tokenEnvKey}`);
  }

  const url = new URL(SERVER_QUERY_URL);
  url.search = new URLSearchParams({ market, type, token }).toString();

  const response = await fetch(url, { method: "GET" });
  if (!response.ok) {
    const errorBody = await response.text();
    throw new Error(`Query failed (${response.status}): ${errorBody}`);
  }

  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    return response.json();
  }

  return response.text();
}

module.exports = {
  queryBusinessServer,
  readEnvValue,
};

