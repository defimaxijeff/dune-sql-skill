# Dune SQL Query Skill

An AI coding assistant skill for generating DuneSQL queries. Works with Claude Code and Cursor AI.

[中文](#中文说明) | [English](#english)

---

## 中文说明

### 功能特性

- **8,654 个表定义**：Spellbook 聚合表 + Decoded 事件表
- **100% 字段覆盖**：所有表都有完整的字段信息
- **18 个协议地址**：包含合约地址和事件 topic
- **秒级查询**：数据已预提取，无需实时 API 调用

### 数据覆盖

| 类型 | 数量 | 说明 |
|------|------|------|
| Spellbook 表 | 6,632 | DEX、NFT、Lending 等聚合表 |
| Decoded 表 | 2,022 | ERC20/721/1155 事件、链基础表 |
| 协议地址 | 18 | Lido、Aave、Jupiter 等 |

**支持的链**: ethereum, arbitrum, optimism, base, polygon, bnb, avalanche_c, gnosis, fantom, celo, zksync, linea, scroll, blast, mantle, solana, sui, aptos

### 安装

#### Claude Code
```bash
git clone https://github.com/defimaxijeff/dune-sql-skill.git ~/.claude/skills/dune-sql-query
```

#### Cursor AI
```bash
git clone https://github.com/defimaxijeff/dune-sql-skill.git ~/.cursor/skills/dune-sql-query
```

### 使用方法

#### 1. 查看表字段

```bash
python scripts/search_schema.py -t dex.trades
python scripts/search_schema.py -t ethereum.transactions
python scripts/search_schema.py -t erc20_polygon.evt_transfer
```

#### 2. 搜索表

```bash
python scripts/search_schema.py uniswap
python scripts/search_schema.py --sector dex --chain ethereum
```

#### 3. 查看协议地址

```bash
python scripts/search_schema.py -p lido
python scripts/search_schema.py --list-protocols
```

#### 4. 统计信息

```bash
python scripts/search_schema.py --stats
```

### 更新数据

如果需要更新表定义，可以运行：

```bash
# 需要设置 Dune API Key
export DUNE_API_KEY=your_key

# 从 Spellbook 仓库提取表定义
python scripts/extract_schema.py /path/to/spellbook

# 通过 Dune API 获取 Decoded 表
python scripts/fetch_decoded_schema.py
```

---

## English

### Features

- **8,654 table definitions**: Spellbook aggregated tables + Decoded event tables
- **100% field coverage**: All tables have complete field information
- **18 protocol addresses**: Contract addresses and event topics
- **Instant queries**: Pre-extracted data, no real-time API calls needed

### Data Coverage

| Type | Count | Description |
|------|-------|-------------|
| Spellbook Tables | 6,632 | DEX, NFT, Lending aggregated tables |
| Decoded Tables | 2,022 | ERC20/721/1155 events, chain base tables |
| Protocol Addresses | 18 | Lido, Aave, Jupiter, etc. |

**Supported chains**: ethereum, arbitrum, optimism, base, polygon, bnb, avalanche_c, gnosis, fantom, celo, zksync, linea, scroll, blast, mantle, solana, sui, aptos

### Installation

#### Claude Code
```bash
git clone https://github.com/defimaxijeff/dune-sql-skill.git ~/.claude/skills/dune-sql-query
```

#### Cursor AI
```bash
git clone https://github.com/defimaxijeff/dune-sql-skill.git ~/.cursor/skills/dune-sql-query
```

### Usage

#### 1. View table fields

```bash
python scripts/search_schema.py -t dex.trades
python scripts/search_schema.py -t ethereum.transactions
```

#### 2. Search tables

```bash
python scripts/search_schema.py uniswap
python scripts/search_schema.py --sector dex --chain ethereum
```

#### 3. View protocol addresses

```bash
python scripts/search_schema.py -p lido
python scripts/search_schema.py --list-protocols
```

### How AI Assistants Use This Skill

After installation, when you mention "Dune", "DuneSQL", "on-chain data", etc., the AI assistant will automatically:

1. Find suitable tables
2. Get field information
3. Generate correct SQL queries

---

## License

MIT License

## Contributing

Pull requests are welcome! For major changes, please open an issue first.
