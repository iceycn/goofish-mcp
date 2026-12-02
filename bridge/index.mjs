import { readFileSync } from "node:fs";
import { Goofish, logger } from "goofish-client";

const MTOP_SUCCESS = "SUCCESS::调用成功";

const FAVOR_BY_KIND = {
  all: "getAllFavorItems",
  reduce: "getReducedPriceItems",
  valid: "getValidItems",
  invalid: "getInvalidItems",
};

const ORDER_BY_STATUS = {
  all: "getAllOrders",
  not_pay: "getUnpaidOrders",
  not_ship: "getUnshippedOrders",
  shipped: "getShippedOrders",
  not_rate: "getUnratedOrders",
  refund: "getRefundOrders",
};

function respond(payload) {
  process.stdout.write(`${JSON.stringify(payload)}\n`);
}

function fail(id, message, error = "API_ERROR") {
  respond({ id, ok: false, error, message });
  process.exit(0);
}

function succeed(id, data) {
  respond({ id, ok: true, data });
  process.exit(0);
}

function mtopResult(id, response) {
  const ret0 = response?.ret?.[0];
  if (ret0 === MTOP_SUCCESS) {
    succeed(id, response);
    return;
  }
  fail(id, ret0 || "unknown mtop error");
}

function wsResult(id, response) {
  if (response?.code === 200) {
    succeed(id, response);
    return;
  }
  const detail =
    response?.code != null
      ? `WebSocket error code ${response.code}`
      : "unknown websocket error";
  fail(id, detail);
}

async function ensureImSession(client) {
  const tokenResp = await client.api.mtop.im.getLoginToken();
  const ret0 = tokenResp?.ret?.[0];
  if (ret0 !== MTOP_SUCCESS) {
    throw new Error(ret0 || "getLoginToken failed");
  }

  const accessToken = tokenResp.data?.accessToken;
  if (!accessToken) {
    throw new Error("missing IM accessToken");
  }

  if (!client.wsClientIm.connected) {
    await client.wsClientIm.connect();
  }

  await client.api.im.auth.register({ token: accessToken });
}

async function dispatch(client, cmd, args) {
  switch (cmd) {
    case "search":
      return client.api.mtop.search.search(args);

    case "item.detail":
      return client.api.mtop.item.getDetail({ itemId: args.itemId });

    case "home.feed":
      return client.api.mtop.home.getFeed(args);

    case "user.nav":
      return client.api.mtop.user.getUserNav();

    case "user.head":
      return client.api.mtop.user.getUserHead(args);

    case "user.query":
      return client.api.mtop.user.queryUser({
        sessionId: args.sessionId,
        type: args.type ?? 0,
        sessionType: args.sessionType ?? 1,
        isOwner: args.isOwner ?? false,
      });

    case "favor.list": {
      const kind = args.kind ?? "all";
      const method = FAVOR_BY_KIND[kind];
      if (!method) {
        throw new Error(`unsupported favor kind: ${kind}`);
      }
      const pageNumber = args.pageNumber ?? 1;
      const rowsPerPage = args.rowsPerPage ?? 20;
      return client.api.mtop.favor[method](pageNumber, rowsPerPage);
    }

    case "order.bought": {
      const status = args.status ?? "all";
      const method = ORDER_BY_STATUS[status];
      if (!method) {
        throw new Error(`unsupported order status: ${status}`);
      }
      const pageNumber = args.pageNumber ?? 1;
      return client.api.mtop.order[method](pageNumber);
    }

    case "im.conversations": {
      await ensureImSession(client);
      return client.api.im.conversation.listNewestPagination({
        startTimeStamp: args.startTimeStamp ?? 0,
        limitNum: args.limitNum ?? 20,
      });
    }

    case "im.createItemConversation": {
      await ensureImSession(client);
      return client.api.im.conversation.createItemConversation(args);
    }

    case "im.sendText": {
      await ensureImSession(client);
      return client.api.im.message.sendTextMessage(args);
    }

    case "im.listen": {
      await ensureImSession(client);
      const timeoutSec = args.timeoutSec ?? 10;
      const messages = [];
      client.api.im.message.onFormattedMessage((message) => {
        messages.push(message);
      });
      await new Promise((resolve) => setTimeout(resolve, timeoutSec * 1000));
      client.wsClientIm.disconnect();
      return messages;
    }

    default:
      throw new Error(`unknown cmd: ${cmd}`);
  }
}

function isMtopResponse(value) {
  return value != null && Array.isArray(value.ret);
}

function isWsResponse(value) {
  return value != null && typeof value === "object" && "headers" in value;
}

async function main() {
  let req;
  try {
    const input = readFileSync(0, "utf8").trim();
    req = JSON.parse(input);
  } catch (err) {
    respond({
      id: "0",
      ok: false,
      error: "BRIDGE_ERROR",
      message: err instanceof Error ? err.message : String(err),
    });
    process.exit(1);
  }

  const id = req.id ?? "0";
  const cmd = req.cmd;
  const cookie = req.cookie;
  const args = req.args ?? {};

  if (!cmd || !cookie) {
    fail(id, "missing cmd or cookie", "BRIDGE_ERROR");
  }

  logger.setLevel(0);

  try {
    const client = new Goofish({ cookie, level: 0 });
    const result = await dispatch(client, cmd, args);

    if (cmd === "im.listen") {
      succeed(id, result);
      return;
    }

    if (isMtopResponse(result)) {
      mtopResult(id, result);
      return;
    }

    if (isWsResponse(result) || result?.code !== undefined) {
      wsResult(id, result);
      return;
    }

    succeed(id, result);
  } catch (err) {
    fail(
      id,
      err instanceof Error ? err.message : String(err),
      "BRIDGE_ERROR",
    );
  }
}

await main();