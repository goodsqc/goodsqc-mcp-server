#!/usr/bin/env python3
"""
GoodsQC MCP Server (Model Context Protocol — stdio JSON-RPC 2.0)
Zero-dependency, read-only MCP server for cross-border shopping link parsing,
warehouse QC inspection benchmarks, and GoodsQC lookup URLs (https://www.goodsqc.com/).

License: MIT
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, unquote, urlparse

SERVER_NAME = "goodsqc-mcp-server"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"

PLATFORM_ALIASES = {
    "weidian": "weidian",
    "wd": "weidian",
    "micro": "weidian",
    "koudai": "weidian",
    "1688": "1688",
    "ali_1688": "1688",
    "ali1688": "1688",
    "alibaba1688": "1688",
    "taobao": "taobao",
    "tmall": "taobao",
    "tb": "taobao",
    "taobaodirect": "taobao",
}

NUMERIC_ID_RE = re.compile(r"^\d{6,}$")
PATH_SEGMENT_RE = re.compile(
    r"/(?:product|item|goods)/(weidian|taobao|tmall|1688|wd|tb|ali_1688|ali1688)/(\d{6,})",
    re.IGNORECASE,
)
CSSBUY_RE = re.compile(r"/item-(weidian|micro|1688|taobao)-(\d{6,})\.html", re.IGNORECASE)

AGENTS: List[Dict[str, str]] = [
    {"name": "Taobao", "slug": "taobao", "type": "marketplace", "qc_finder_url": "https://www.goodsqc.com/taobao-qc-finder"},
    {"name": "Weidian", "slug": "weidian", "type": "marketplace", "qc_finder_url": "https://www.goodsqc.com/weidian-qc-finder"},
    {"name": "1688", "slug": "1688", "type": "marketplace", "qc_finder_url": "https://www.goodsqc.com/1688-qc-finder"},
    {"name": "KakoBuy", "slug": "kakobuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/kakobuy-qc-finder"},
    {"name": "Oopbuy", "slug": "oopbuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/oopbuy-qc-finder"},
    {"name": "LitBuy", "slug": "litbuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/litbuy-qc-finder"},
    {"name": "CNFans", "slug": "cnfans", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/cnfans-qc-finder"},
    {"name": "ACBuy", "slug": "acbuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/acbuy-qc-finder"},
    {"name": "AllChinaBuy", "slug": "allchinabuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/allchinabuy-qc-finder"},
    {"name": "Superbuy", "slug": "superbuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/superbuy-qc-finder"},
    {"name": "CSSBuy", "slug": "cssbuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/cssbuy-qc-finder"},
    {"name": "JoyaBuy", "slug": "joyabuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/joyabuy-qc-finder"},
    {"name": "Hipobuy", "slug": "hipobuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/hipobuy-qc-finder"},
    {"name": "WheeBuy", "slug": "wheebuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/wheebuy-qc-finder"},
    {"name": "BBDBuy", "slug": "bbdbuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/bbdbuy-qc-finder"},
    {"name": "ITaoBuy", "slug": "itaobuy", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/itaobuy-qc-finder"},
    {"name": "USFans", "slug": "usfans", "type": "shopping_agent", "qc_finder_url": "https://www.goodsqc.com/usfans-qc-finder"},
]

CATEGORY_BENCHMARKS: Dict[str, Dict[str, Any]] = {
    "t-shirt": {
        "name": "T-Shirts",
        "weight_grams": [180, 360],
        "volumetric_risk": "Low",
        "checks": ["fabric gsm thickness", "neck rib symmetry", "shoulder width on ruler mat", "print clarity"],
        "url": "https://www.goodsqc.com/classification/t-shirt/93",
    },
    "hoodies": {
        "name": "Hoodies",
        "weight_grams": [650, 1500],
        "volumetric_risk": "Medium",
        "checks": ["fleece weight in grams", "hood structure", "cuff ribbing", "pocket alignment"],
        "url": "https://www.goodsqc.com/classification/hoodies/90",
    },
    "knitwear": {
        "name": "Knitwear & Sweaters",
        "weight_grams": [350, 900],
        "volumetric_risk": "Medium",
        "checks": ["knit gauge consistency", "pulled threads", "sleeve length", "color tone under LED"],
        "url": "https://www.goodsqc.com/classification/knitwear/91",
    },
    "outerwear": {
        "name": "Jackets & Outerwear",
        "weight_grams": [700, 2200],
        "volumetric_risk": "High",
        "checks": ["zipper/snap hardware", "insulation loft", "lining seams", "vacuum-pack suitability"],
        "url": "https://www.goodsqc.com/classification",
    },
    "bottoms": {
        "name": "Trousers & Denim",
        "weight_grams": [450, 1150],
        "volumetric_risk": "Low",
        "checks": ["waist flat measurement", "inseam length", "hem stitching", "wash color consistency"],
        "url": "https://www.goodsqc.com/classification",
    },
    "footwear": {
        "name": "Footwear",
        "weight_grams": [800, 1900],
        "volumetric_risk": "High",
        "checks": ["left-right symmetry", "insole cm measurement", "sole glue seams", "box removal savings"],
        "url": "https://www.goodsqc.com/classification",
    },
    "bags": {
        "name": "Bags & Accessories",
        "weight_grams": [250, 1400],
        "volumetric_risk": "Medium",
        "checks": ["hardware finish", "strap stitching", "zipper alignment", "interior lining"],
        "url": "https://www.goodsqc.com/classification",
    },
}


def normalize_platform(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    cleaned = value.strip().lower()
    if cleaned in PLATFORM_ALIASES:
        return PLATFORM_ALIASES[cleaned]
    if "weidian" in cleaned:
        return "weidian"
    if "1688" in cleaned:
        return "1688"
    if "taobao" in cleaned or "tmall" in cleaned:
        return "taobao"
    return None


def build_marketplace_url(platform: str, item_id: str) -> str:
    if platform == "weidian":
        return f"https://weidian.com/item.html?itemID={item_id}"
    if platform == "1688":
        return f"https://detail.1688.com/offer/{item_id}.html"
    if platform == "taobao":
        return f"https://item.taobao.com/item.htm?id={item_id}"
    raise ValueError(f"Unsupported platform: {platform}")


def _first(qs: Dict[str, List[str]], *keys: str) -> Optional[str]:
    for key in keys:
        vals = qs.get(key)
        if vals and vals[0]:
            return vals[0]
    return None


def parse_marketplace_link(raw_url: str, depth: int = 0) -> Optional[Dict[str, str]]:
    if not raw_url or depth > 3:
        return None
    parsed = urlparse(raw_url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None

    host = (parsed.hostname or "").lower()
    qs = parse_qs(parsed.query)

    for key in ("url", "link", "productLink", "itemUrl", "target"):
        nested = _first(qs, key)
        if nested:
            decoded = unquote(nested)
            if decoded.startswith(("http://", "https://")):
                inner = parse_marketplace_link(decoded, depth + 1)
                if inner:
                    return inner

    platform: Optional[str] = None
    item_id: Optional[str] = None

    if "weidian.com" in host:
        platform = "weidian"
        m = re.search(r"(\d{6,})", parsed.path)
        item_id = _first(qs, "itemID", "itemId", "id") or (m.group(1) if m else None)
    elif "1688.com" in host:
        platform = "1688"
        m = re.search(r"offer/(\d{6,})", parsed.path, re.IGNORECASE)
        item_id = (m.group(1) if m else None) or _first(qs, "offerId", "id")
    elif "taobao.com" in host or "tmall.com" in host:
        platform = "taobao"
        m = re.search(r"i(\d{6,})\.htm", parsed.path, re.IGNORECASE)
        item_id = _first(qs, "id", "itemId") or (m.group(1) if m else None)
    else:
        raw_plat = _first(qs, "shop_type", "platform", "source", "channel", "type")
        raw_id = _first(qs, "id", "itemId", "itemID", "spuNo", "goodsId")
        if raw_plat and raw_id:
            platform = normalize_platform(raw_plat)
            item_id = raw_id
        if not platform or not item_id:
            seg = PATH_SEGMENT_RE.search(parsed.path)
            if seg:
                platform = normalize_platform(seg.group(1))
                item_id = seg.group(2)
        if not platform or not item_id:
            css = CSSBUY_RE.search(parsed.path)
            if css:
                platform = normalize_platform(css.group(1))
                item_id = css.group(2)

    if not platform or not item_id or not NUMERIC_ID_RE.match(item_id):
        return None

    return {
        "platform": platform,
        "item_id": item_id,
        "canonical_marketplace_url": build_marketplace_url(platform, item_id),
        "goodsqc_url": f"https://www.goodsqc.com/product/{platform}/{item_id}",
    }


TOOLS: List[Dict[str, Any]] = [
    {
        "name": "parse_marketplace_link",
        "description": "Parse any Taobao, Tmall, Weidian, 1688, or cross-border shopping-agent product URL into canonical platform, numeric item ID, marketplace URL, and direct GoodsQC warehouse QC photo lookup URL.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Direct Chinese marketplace URL or shopping-agent wrapper URL (e.g., KakoBuy, Oopbuy, CNFans, Superbuy, CSSBuy).",
                }
            },
            "required": ["url"],
        },
    },
    {
        "name": "build_goodsqc_lookup",
        "description": "Build a direct GoodsQC warehouse QC photo URL (15.5M+ real QC photos) from a marketplace platform slug and numeric item ID.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "platform": {
                    "type": "string",
                    "description": "Marketplace name or alias: taobao, tmall, weidian, wd, 1688, ali_1688.",
                },
                "item_id": {
                    "type": "string",
                    "description": "Numeric product or offer ID (at least 6 digits).",
                },
            },
            "required": ["platform", "item_id"],
        },
    },
    {
        "name": "list_supported_agents",
        "description": "List all Chinese marketplaces and cross-border shopping agents supported by GoodsQC along with their dedicated QC Finder URLs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["all", "marketplace", "shopping_agent"],
                    "description": "Optional filter by entity type (default: all).",
                }
            },
        },
    },
    {
        "name": "get_qc_category_benchmark",
        "description": "Return pre-shipment warehouse QC inspection checkpoints, typical gram-weight bounds, and volumetric air-freight risk for a product category.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Optional category slug (t-shirt, hoodies, knitwear, outerwear, bottoms, footwear, bags). Omit to list all categories.",
                }
            },
        },
    },
]

RESOURCES: List[Dict[str, Any]] = [
    {
        "uri": "goodsqc://agents",
        "name": "GoodsQC Supported Marketplaces & Shopping Agents",
        "description": "Structured registry of 3 marketplaces and 14 shopping agents with direct GoodsQC QC Finder links.",
        "mimeType": "application/json",
    },
    {
        "uri": "goodsqc://qc-benchmarks",
        "name": "GoodsQC Pre-Shipment Warehouse QC Benchmarks (2026)",
        "description": "Category-level gram-weight bounds, QC photo inspection checkpoints, and volumetric shipping risk.",
        "mimeType": "application/json",
    },
]


def handle_tool_call(name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    if name == "parse_marketplace_link":
        url = str(arguments.get("url", ""))
        parsed = parse_marketplace_link(url)
        if not parsed:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {
                                "ok": False,
                                "error": "Could not extract a valid Taobao, Weidian, or 1688 item ID from the supplied URL.",
                                "homepage": "https://www.goodsqc.com/",
                            },
                            indent=2,
                        ),
                    }
                ],
                "isError": True,
            }
        return {
            "content": [{"type": "text", "text": json.dumps({"ok": True, **parsed}, indent=2)}]
        }

    if name == "build_goodsqc_lookup":
        plat = normalize_platform(str(arguments.get("platform", "")))
        item_id = str(arguments.get("item_id", "")).strip()
        if not plat or not NUMERIC_ID_RE.match(item_id):
            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {"ok": False, "error": "Provide a valid platform (taobao/weidian/1688) and numeric item_id (6+ digits)."},
                            indent=2,
                        ),
                    }
                ],
                "isError": True,
            }
        payload = {
            "ok": True,
            "platform": plat,
            "item_id": item_id,
            "canonical_marketplace_url": build_marketplace_url(plat, item_id),
            "goodsqc_url": f"https://www.goodsqc.com/product/{plat}/{item_id}",
            "discord_bot_url": "https://www.goodsqc.com/discord-bot",
        }
        return {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}

    if name == "list_supported_agents":
        kind = str(arguments.get("type", "all")).lower()
        items = AGENTS if kind == "all" else [a for a in AGENTS if a["type"] == kind]
        payload = {
            "source": "https://www.goodsqc.com/",
            "dataset_doi": "https://zenodo.org/records/25589334",
            "count": len(items),
            "items": items,
        }
        return {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}

    if name == "get_qc_category_benchmark":
        cat = str(arguments.get("category", "")).strip().lower()
        if not cat:
            payload = {
                "source": "https://www.goodsqc.com/",
                "dataset_doi": "https://zenodo.org/records/25589334",
                "categories": CATEGORY_BENCHMARKS,
            }
            return {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}
        if cat not in CATEGORY_BENCHMARKS:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {"ok": False, "error": f"Unknown category '{cat}'. Available: {sorted(CATEGORY_BENCHMARKS.keys())}"},
                            indent=2,
                        ),
                    }
                ],
                "isError": True,
            }
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps({"ok": True, "category": cat, **CATEGORY_BENCHMARKS[cat]}, indent=2),
                }
            ]
        }

    return {
        "content": [{"type": "text", "text": f"Unknown tool: {name}"}],
        "isError": True,
    }


def handle_request(req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        client_proto = params.get("protocolVersion") or PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_proto,
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        result = handle_tool_call(str(params.get("name", "")), params.get("arguments") or {})
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES}}

    if method == "resources/read":
        uri = str(params.get("uri", ""))
        if uri == "goodsqc://agents":
            data = {"source": "https://www.goodsqc.com/", "items": AGENTS}
        elif uri == "goodsqc://qc-benchmarks":
            data = {"source": "https://www.goodsqc.com/", "categories": CATEGORY_BENCHMARKS}
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "contents": [
                    {"uri": uri, "mimeType": "application/json", "text": json.dumps(data, indent=2)}
                ]
            },
        }

    if req_id is None:
        return None

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
