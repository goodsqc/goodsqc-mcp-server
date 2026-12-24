# GoodsQC MCP Server

Zero-dependency, read-only **Model Context Protocol (MCP)** server built by **[GoodsQC](https://www.goodsqc.com/)** (**15.5M+ real warehouse QC photos** across **860,000+ Taobao, Weidian, and 1688 products**, adding **+50,000 photos daily**).

Connect Claude Desktop, Cursor, ChatGPT, or any MCP-compatible AI agent to parse cross-border shopping links, inspect supported agent directories, check category pre-shipment QC benchmarks, and generate direct **[GoodsQC QC Finder](https://www.goodsqc.com/)** photo lookup links.

## Tools Included

| Tool | Description |
|---|---|
| `parse_marketplace_link` | Unwrap any Taobao, Tmall, Weidian, 1688, or shopping-agent URL (KakoBuy, Oopbuy, LitBuy, CNFans, ACBuy, AllChinaBuy, Superbuy, CSSBuy, JoyaBuy, Hipobuy, WheeBuy, USFans) into canonical platform, numeric `item_id`, and direct `goodsqc.com/product/{platform}/{item_id}` URL. |
| `build_goodsqc_lookup` | Construct canonical marketplace and GoodsQC warehouse QC lookup URLs from a platform and numeric item ID. |
| `list_supported_agents` | Return the structured registry of 3 Chinese marketplaces and 14 cross-border shopping agents with GoodsQC finder endpoints. |
| `get_qc_category_benchmark` | Retrieve pre-shipment QC inspection checkpoints, typical gram-weight bounds, and volumetric air-freight risk across apparel, footwear, and bag categories. |

## MCP Resources

- `goodsqc://agents` — JSON registry of marketplaces and shopping agents
- `goodsqc://qc-benchmarks` — Category-level QC inspection and weight reference dataset

## Quick Start (Zero Dependencies — Python 3 Stdlib)

```bash
python3 server.py
```

Run tests:

```bash
python3 -m unittest -v test_server.py
```

### Claude Desktop / Cursor MCP Config

```json
{
  "mcpServers": {
    "goodsqc": {
      "command": "python3",
      "args": ["/path/to/goodsqc-mcp-server/server.py"]
    }
  }
}
```

### Docker (Glama / Smithery Compatible)

```bash
docker build -t goodsqc-mcp-server .
docker run -i --rm goodsqc-mcp-server
```

## Official Links & Open Data

- **Main QC Finder Platform:** https://www.goodsqc.com/
- 
- **Official MCP Registry:** https://registry.modelcontextprotocol.io/v0/servers?search=io.github.goodsqc/goodsqc-mcp-server (`io.github.goodsqc/goodsqc-mcp-server`)
- 
- **Chrome Web Store Extension:** https://chromewebstore.google.com/detail/goodsqc-qc-finder/hbobfjacmcdlgopnhjmanhlkllmpllka


- **Documentation & Interactive Link Parser:** https://goodsqc.github.io/
- **Browser Extension (Chrome / Firefox / Edge):** https://github.com/goodsqc/goodsqc-browser-extension
- **Open-Source JS/Python Link Parser:** https://github.com/goodsqc/china-shopping-link-parser
- **HuggingFace Open Dataset:** https://huggingface.co/datasets/goodsqc/warehouse-qc-benchmarks-2026
- **Zenodo CERN Permanent DOI:** https://zenodo.org/records/25589334 (`10.5281/zenodo.25589334`)
- **Discord QC Bot:** https://www.goodsqc.com/discord-bot
- **Contact:** contact@goodsqc.com

## License

MIT License — see [LICENSE](./LICENSE).
