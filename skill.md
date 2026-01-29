---
name: dune-sql-query
description: Generate efficient DuneSQL queries using Spellbook tables, decoded tables, and protocol addresses. Use when the user mentions Dune, DuneSQL, blockchain analytics, or asks for on-chain data queries.
---

# DuneSQL Query Generator

基于 Spellbook 聚合表、Decoded 表和协议地址快速生成高效的 DuneSQL 查询代码。

## 数据统计

| 数据类型 | 数量 | 说明 |
|---------|------|------|
| Spellbook 表 | 6,632 | 聚合表（100% 有字段定义） |
| Decoded 表 | 2,022 | 合约事件表 + 链基础表（100% 有字段定义） |
| **总计** | **8,654** | 所有表都有完整字段信息 |
| 协议地址 | 18 | 合约地址、事件 topic |

**覆盖范围：**
- 15 条 EVM 链 (ethereum, arbitrum, optimism, base, polygon, bnb, avalanche_c, gnosis, fantom, celo, zksync, linea, scroll, blast, mantle)
- 链基础表: transactions, logs, traces, blocks, creation_traces
- ERC20/ERC721/ERC1155 转账和授权事件 (全链覆盖)
- 所有主流 DEX (Uniswap, Sushi, Curve, Balancer, PancakeSwap, Velodrome...)
- 所有主流 NFT 市场 (OpenSea, Blur, X2Y2, LooksRare, MagicEden...)
- 借贷协议 (Aave, Compound, Morpho, Spark...)
- Solana, Sui, Aptos 链原生表和聚合表

## 快速查表工具

**数据已预提取到 Skill 目录，秒级响应：**

```bash
# 搜索表或协议（关键词搜索）
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py polymarket

# 查看指定表的所有字段
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py --table dex.trades
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py -t erc20_polygon.evt_transfer

# 查看协议地址和事件 topic
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py --protocol lido
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py -p puffer

# 列出所有表
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py --list-tables
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py -l dex

# 列出所有已保存的协议
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py --list-protocols

# 按领域/链过滤
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py --sector dex
python ~/.claude/skills/dune-sql-query/scripts/search_schema.py --chain ethereum
```

## 核心原则

### 1. 优先使用聚合表 (Spellbook)
```sql
-- ✅ 优先: 直接使用聚合表
SELECT * FROM dex.trades WHERE blockchain = 'ethereum'
SELECT * FROM nft.trades WHERE blockchain = 'ethereum'
SELECT * FROM tokens.transfers WHERE blockchain = 'ethereum'

-- ⚠️ 其次: 使用 decoded 表（聚合表不覆盖的数据）
SELECT * FROM polymarket_polygon.ctfexchange_evt_orderfilled
```

### 2. 非 EVM 链使用链原生表
```sql
-- Solana: 使用 instruction_calls_decoded 或 transfers
SELECT * FROM solana.instruction_calls_decoded WHERE executing_account = 'JUP...'
SELECT * FROM tokens_solana.transfers WHERE token_mint_address = '...'

-- Sui: 使用 events 表
SELECT * FROM sui.events WHERE event_type LIKE '0xf95b...'

-- Aptos: 使用 events 表并解析 JSON
SELECT
    JSON_EXTRACT_SCALAR(data, '$.amount') AS amount
FROM aptos.events
WHERE event_type = '0x111ae3e5bc816a5e63c2da97d0aa3886519e0cd5e4b046659fa35796bd11542a::router::MintEvent'
```

### 3. 必须指定过滤条件
```sql
-- 必须指定 blockchain
WHERE blockchain = 'ethereum'

-- 必须指定时间范围（使用分区字段提升性能）
WHERE block_date >= DATE '2024-01-01'
WHERE block_time >= NOW() - INTERVAL '7' DAY
```

## 表类型说明

| 类型 | 示例 | 数据来源 | 查询方式 |
|------|------|---------|---------|
| **聚合表** | `dex.trades`, `nft.trades` | Spellbook | `-t dex.trades` |
| **Decoded 表** | `polymarket_polygon.ctfexchange_evt_orderfilled` | 合约 ABI | `-t polymarket_polygon...` |
| **链原生表** | `ethereum.logs`, `sui.events` | 链数据 | `-t ethereum.logs` |
| **协议地址** | Lido, Puffer 合约 | 手动收录 | `-p lido` |

## 主要聚合表速查

### dex.trades - DEX 交易
```sql
SELECT
    blockchain,           -- 链名称
    project,              -- DEX 名称 (uniswap, sushiswap, curve...)
    version,              -- 协议版本
    block_time,           -- 交易时间
    block_date,           -- 日期（分区字段）
    token_bought_symbol,  -- 买入代币符号
    token_sold_symbol,    -- 卖出代币符号
    token_pair,           -- 交易对 (ETH/USDC)
    token_bought_amount,  -- 买入数量（已处理精度）
    token_sold_amount,    -- 卖出数量（已处理精度）
    amount_usd,           -- USD 金额
    token_bought_address, -- 买入代币合约地址
    token_sold_address,   -- 卖出代币合约地址
    taker,                -- 买方地址
    maker,                -- 卖方地址
    project_contract_address, -- DEX 合约地址
    tx_hash,              -- 交易哈希
    tx_from,              -- 交易发起者
    evt_index             -- 事件索引
FROM dex.trades
WHERE blockchain = 'ethereum'
  AND block_date >= DATE '2024-01-01'
```

### dex_solana.trades - Solana DEX 交易
```sql
SELECT
    block_time,
    block_date,
    project,              -- raydium, orca, jupiter...
    token_bought_symbol,
    token_sold_symbol,
    token_bought_amount,
    token_sold_amount,
    amount_usd,
    trader_id,            -- Solana 钱包地址
    tx_id                 -- 交易签名
FROM dex_solana.trades
WHERE block_date >= DATE '2024-01-01'
```

### dex_sui.trades - Sui DEX 交易
```sql
SELECT
    block_time,
    project,              -- cetus, momentum, turbos...
    token_bought_symbol,
    token_sold_symbol,
    amount_usd,
    sender,               -- 交易发起者
    transaction_digest    -- 交易哈希
FROM dex_sui.trades
WHERE project = 'cetus'
```

### tokens.transfers - 代币转账
```sql
SELECT
    blockchain,
    block_time,
    block_date,
    tx_hash,
    contract_address,  -- 代币合约地址
    symbol,            -- 代币符号
    "from",            -- 发送地址
    "to",              -- 接收地址
    amount,            -- 转账数量（已处理精度）
    amount_raw,        -- 原始数量
    amount_usd         -- USD 金额
FROM tokens.transfers
WHERE blockchain = 'ethereum'
  AND block_date >= DATE '2024-01-01'
```

### prices.usd - 代币价格
```sql
SELECT
    blockchain,
    contract_address,
    symbol,
    decimals,
    minute,            -- 价格时间（分钟级）
    price              -- USD 价格
FROM prices.usd
WHERE blockchain = 'ethereum'
  AND minute >= DATE '2024-01-01'
```

### nft.trades - NFT 交易
```sql
SELECT
    blockchain,
    project,           -- opensea, blur, x2y2...
    version,
    block_time,
    token_id,
    collection,        -- 集合名称
    nft_contract_address,
    amount_usd,
    token_standard,    -- erc721, erc1155
    trade_type,
    trade_category,    -- 买/卖
    seller,
    buyer,
    tx_hash
FROM nft.trades
WHERE blockchain = 'ethereum'
  AND block_date >= DATE '2024-01-01'
```

## 已保存的协议地址

已收录 17 个协议的合约地址和事件 topic，使用 `--protocol <名称>` 查看详情：

### Ethereum
- **Lido** (liquid_staking): 19 合约 - stETH, StakingRouter, WithdrawalQueue...
- **Fluid** (lending): 29 合约 - Liquidity, fTokens, Vaults...
- **SparkLend** (lending): Pool, PoolAddressesProvider
- **Maple/Syrup** (lending): Syrup USDC/USDT Vaults
- **Stader** (liquid_staking): 2 合约, 8 事件 topic
- **Puffer** (liquid_restaking): 3 合约, 15 事件 topic
- **Renzo** (liquid_restaking): 23 合约 - RestakeManager, WithdrawQueue...
- **Frax Ether** (liquid_staking): frxETH, sfrxETH, FraxEtherMinter...

### BNB Chain
- **Venus** (lending): 11 合约, 11 事件 topic - Comptroller, VTokens...

### Avalanche
- **Benqi** (liquid_staking): 7 合约 - sAVAX, VeQi...

### Solana
- **Jupiter** (dex_aggregator): 5 Program IDs
- **Kamino Lend** (lending): decoded 表名
- **Orca Whirlpool** (dex): Spellbook 表 + decoded 表

### Sui
- **Suilend** (lending): event_type 前缀
- **Momentum** (dex): dex_sui.trades 过滤
- **Cetus** (dex): dex_sui.trades 过滤

### Aptos
- **Amnis Finance** (liquid_staking): MintEvent, WithdrawEvent 类型

## 常用查询模式

### 模式1: DEX 交易量统计
```sql
SELECT
    DATE_TRUNC('day', block_time) AS day,
    project,
    COUNT(*) AS trades,
    SUM(amount_usd) AS volume_usd
FROM dex.trades
WHERE blockchain = 'ethereum'
  AND block_date >= DATE '2024-01-01'
  AND amount_usd IS NOT NULL
GROUP BY 1, 2
ORDER BY 1 DESC
```

### 模式2: 使用协议地址查询事件
```sql
-- 使用 topic0 过滤特定事件
SELECT
    block_time,
    tx_hash,
    data
FROM ethereum.logs
WHERE contract_address = 0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84  -- Lido stETH
  AND topic0 = 0x...  -- 特定事件的 topic0
  AND block_time >= NOW() - INTERVAL '7' DAY
```

### 模式3: Solana Program 调用分析
```sql
SELECT
    DATE_TRUNC('day', block_time) AS day,
    COUNT(DISTINCT tx_signer) AS users
FROM solana.instruction_calls
WHERE executing_account IN (
    'JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4',  -- Jupiter v6
    'JUP4Fb2cqiRUcaTHdrPC8h2gNsA2ETXiPDD33WcGuJB'   -- Jupiter v4
)
  AND block_date >= DATE '2024-01-01'
GROUP BY 1
```

### 模式4: Sui 协议交易分析
```sql
SELECT
    DATE_TRUNC('day', block_time) AS day,
    COUNT(DISTINCT sender) AS users,
    SUM(amount_usd) AS volume
FROM dex_sui.trades
WHERE project = 'cetus'
GROUP BY 1
ORDER BY 1 DESC
```

### 模式5: Aptos 事件解析
```sql
SELECT
    block_date AS day,
    CAST(JSON_EXTRACT_SCALAR(data, '$.amapt') AS DOUBLE) / 1e8 AS amount
FROM aptos.events
WHERE event_type = '0x111ae3e5bc816a5e63c2da97d0aa3886519e0cd5e4b046659fa35796bd11542a::router::MintEvent'
  AND tx_success = true
```

### 模式6: Open Interest (TVL) 计算
```sql
WITH oi_raw AS (
    -- 转入
    SELECT DATE_TRUNC('day', evt_block_time) AS day, SUM(value / 1e6) AS value
    FROM erc20_polygon.evt_transfer
    WHERE "to" = 0x4D97DCd97eC945f40cF65F87097ACe5EA0476045  -- 合约地址
      AND contract_address = 0x2791bca1f2de4661ed88a30c99a7a9449aa84174  -- USDC
    GROUP BY 1
    UNION ALL
    -- 转出
    SELECT DATE_TRUNC('day', evt_block_time) AS day, -SUM(value / 1e6) AS value
    FROM erc20_polygon.evt_transfer
    WHERE "from" = 0x4D97DCd97eC945f40cF65F87097ACe5EA0476045
      AND contract_address = 0x2791bca1f2de4661ed88a30c99a7a9449aa84174
    GROUP BY 1
)
SELECT day, SUM(SUM(value)) OVER (ORDER BY day) AS open_interest
FROM oi_raw
GROUP BY 1
```

## DuneSQL 语法要点

### 地址格式
```sql
-- 正确：使用 0x 前缀，不加引号
WHERE taker = 0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045

-- 错误：不要用引号
WHERE taker = '0xd8dA...'
```

### 时间处理
```sql
-- 推荐：使用 DATE 字面量
WHERE block_date >= DATE '2024-01-01'

-- 动态时间
WHERE block_time >= NOW() - INTERVAL '7' DAY
WHERE block_date >= CURRENT_DATE - INTERVAL '30' DAY
```

### JSON 解析
```sql
-- 提取 JSON 字段
JSON_EXTRACT_SCALAR(data, '$.amount')
JSON_EXTRACT_SCALAR(data, '$.user')

-- 转换类型
CAST(JSON_EXTRACT_SCALAR(data, '$.amount') AS DOUBLE) / 1e8
```

### 数组操作
```sql
-- 展开数组
SELECT t.tx_hash, item
FROM table t
CROSS JOIN UNNEST(t.array_column) AS t(item)
```

## 性能优化

1. **始终指定 blockchain** - 这是分区字段
2. **限制时间范围** - 用 `block_date` 或 `block_month`
3. **避免 SELECT *** - 只选需要的字段
4. **使用 LIMIT** - 开发调试时加 LIMIT
5. **用 APPROX_DISTINCT 替代 COUNT(DISTINCT)** - 大数据集更快

## 支持的链

**EVM 链**: `ethereum`, `arbitrum`, `optimism`, `base`, `polygon`, `bnb`, `avalanche_c`, `gnosis`, `fantom`, `celo`, `zksync`, `linea`, `scroll`, `blast`, `mantle`

**非 EVM 链**: `solana`, `sui`, `aptos`, `tron`

## 数据文件位置

- `~/.claude/skills/dune-sql-query/data/tables.json` - Spellbook 表定义
- `~/.claude/skills/dune-sql-query/data/decoded_tables.json` - Decoded 表字段
- `~/.claude/skills/dune-sql-query/data/protocol_addresses.json` - 协议地址和事件
- `~/.claude/skills/dune-sql-query/data/index.json` - 搜索索引
